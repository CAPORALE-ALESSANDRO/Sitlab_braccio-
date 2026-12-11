import os
from datetime import datetime
import cv2
import sys
import threading
import time

AREA_MINIMA = 1500

# Collegamento al simulatore ArmAI (disattivato)
# import os
# os.environ["ARMAI_URL"] = "http://192.168.103.62:8003"
# from armai_http import *

def elabora_frame(frame):
    """Disegna la forma rossa e restituisce anche la maschera."""
    rosso_trovato = False
    # 1) Passiamo da BGR a HSV.
    #
    #    BGR e HSV sono due modi DIVERSI di descrivere LO STESSO colore:
    #    stessi pixel, numeri diversi. cvtColor() fa solo il "cambio di linguaggio".
    #
    #    BGR = quanta luce Blu, Verde, Rossa c'e' nel pixel (ognuna da 0 a 255).
    #          E' come la camera "vede": tre lampadine colorate mescolate.
    #          Problema: lo stesso oggetto rosso, in ombra o al sole, ha numeri
    #          molto diversi su TUTTI E TRE i canali. Esempi di "rosso":
    #              rosso al sole   -> (B, G, R) = ( 30,  40, 230)
    #              rosso in ombra  -> (B, G, R) = ( 10,  15,  90)
    #          Difficile scrivere una regola semplice che li prenda entrambi.
    #
    #    HSV = come descriverebbe il colore una persona:
    #          H (Hue, tinta)        -> QUALE colore e' (rosso, giallo, verde, blu...)
    #                                   e' un angolo sulla "ruota dei colori".
    #                                   In OpenCV va da 0 a 179 (cioe' i gradi 0-360 diviso 2,
    #                                   per farli stare in un byte).
    #          S (Saturation)        -> QUANTO e' vivo il colore (0 = grigio, 255 = colore pieno)
    #          V (Value, luminosita')-> QUANTO e' chiaro (0 = nero, 255 = massima luce)
    #          Gli stessi due rossi di prima in HSV diventano circa:
    #              rosso al sole   -> (H, S, V) = (  2, 222, 230)
    #              rosso in ombra  -> (H, S, V) = (  2, 227,  90)
    #          La TINTA H resta uguale: cambia quasi solo V, cioe' la luce!
    #
    #    Ecco perche' per cercare "un colore" conviene HSV: basta guardare H
    #    e mettere dei limiti larghi su S e V.
    #
    #    Alcuni colori puri nei due sistemi (OpenCV):
    #        colore    BGR              HSV
    #        rosso     (  0,   0, 255)  (  0, 255, 255)
    #        giallo    (  0, 255, 255)  ( 30, 255, 255)
    #        verde     (  0, 255,   0)  ( 60, 255, 255)
    #        blu       (255,   0,   0)  (120, 255, 255)
    #        bianco    (255, 255, 255)  (  qualsiasi H, 0, 255)  <- S = 0: nessun colore
    #        nero      (  0,   0,   0)  (  qualsiasi H, qualsiasi S, 0)  <- V = 0: nessuna luce
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    # 2) Costruiamo la maschera del rosso.
    #    Il rosso sta a CAVALLO dello zero nella ruota dei colori:
    #    una parte e' vicino a H=0, l'altra vicino a H=179.
    #    Quindi servono DUE intervalli, che poi uniamo.
    #    Ogni limite e' (H, S, V): S e V minimi alti per scartare grigi e zone scure.
    maschera_bassa = cv2.inRange(hsv, (0, 120, 70), (10, 255, 255))
    maschera_alta = cv2.inRange(hsv, (170, 120, 70), (179, 255, 255))
    maschera = maschera_bassa | maschera_alta  # "|" = OR pixel per pixel
    # 3) Cerchiamo i contorni delle macchie bianche nella maschera.
    #    RETR_EXTERNAL: solo i contorni esterni (ignora i "buchi").
    #    CHAIN_APPROX_SIMPLE: salva solo i punti essenziali del bordo.
    #
    #    ESEMPIO: maschera 8x8 (1 = bianco, 0 = nero) con una macchia
    #    che ha un "buco" al centro e una seconda macchia piccola:
    #
    #        0 0 0 0 0 0 0 0
    #        0 1 1 1 1 1 0 0
    #        0 1 0 0 0 1 0 0     <- buco nero dentro la macchia
    #        0 1 0 0 0 1 0 0
    #        0 1 1 1 1 1 0 0
    #        0 0 0 0 0 0 0 0
    #        0 0 0 0 0 0 1 1     <- seconda macchia piccola
    #        0 0 0 0 0 0 1 1
    #
    #    - RETR_EXTERNAL trova 2 contorni: il bordo esterno del quadrato grande
    #      e quello della macchia piccola. Il bordo del buco e' ignorato.
    #      (RETR_LIST ne troverebbe 3, aggiungendo anche il bordo del buco.)
    #
    #    - CHAIN_APPROX_SIMPLE: il lato in alto del quadrato grande ha 5 pixel
    #      bianchi in fila, (1,1) (2,1) (3,1) (4,1) (5,1).
    #        CHAIN_APPROX_NONE   -> salva TUTTI i pixel del bordo
    #        CHAIN_APPROX_SIMPLE -> salva solo gli ANGOLI: i tratti dritti si
    #                               riassumono con i due estremi, (1,1) e (5,1).
    #      Un rettangolo si riduce a 4 punti: meno memoria, calcoli piu' veloci.
    #
    #    Cosa restituisce:
    #      contorni = LISTA con un elemento per ogni macchia (qui: 2 elementi).
    #                 Ogni elemento e' un array di punti (x, y), ad esempio
    #                 [[1,1], [1,4], [5,4], [5,1]] per la macchia grande.
    #      _        = la "gerarchia" fra contorni (quale sta dentro quale):
    #                 non ci serve, quindi la ignoriamo.
    #    Se la maschera e' tutta nera, "contorni" e' vuoto (vedi il passo 4).
    contorni, _ = cv2.findContours(maschera, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    # 4) Se c'e' almeno una macchia, prendiamo la piu' grande
    if contorni:
        piu_grande = max(contorni, key=cv2.contourArea)
        area = cv2.contourArea(piu_grande)

        if area > AREA_MINIMA:
            
            rosso_trovato = True
            
            # Il rettangolo "dritto" piu' piccolo che contiene la macchia
            x, y, larghezza, altezza = cv2.boundingRect(piu_grande)

            cv2.rectangle(
                frame,
                (x, y),                          # angolo in alto a sinistra
                (x + larghezza, y + altezza),    # angolo in basso a destra
                (0, 255, 0),                     # colore BGR: verde
                2,                               # spessore
            )
            cv2.putText(
                frame,
                f"ROSSO  area={int(area)}",
                (x, y - 10),                     # appena sopra il rettangolo
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 0),
                2,
            )

    # Data e ora come nel passo 3
    testo = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    cv2.putText(frame, testo, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)

    return frame, maschera, rosso_trovato

# ============================================================
# FUNZIONE CHE GESTISCE I MOVIMENTI DEL BRACCIO
# ============================================================

def ciclo_braccio(stop_event):

    # All'avvio il braccio dovrebbe tornare alla posizione iniziale HOME.
    # Per ora il comando reale è commentato e viene solamente stampato.
    print("\nGO HOME")

    # Comando da riattivare quando si utilizzerà il simulatore:
    # run_action("go_home", token=token)
    # wait_until_idle() attende che il braccio abbia terminato il movimento.

    print("Posizione iniziale raggiunta.")
    print("\nINIZIO MOVIMENTO BRACCIO")

    # Creiamo una lista contenente i movimenti che il braccio deve eseguire.
    # Ogni movimento contiene:
    # - un nome, che verrà mostrato nel terminale;
    # - un dizionario con le coordinate dello spostamento.
    movimenti = [
        ("MOVE BASE - DESTRA", {"dy_mm": -10}),
        ("MOVE BASE - SINISTRA", {"dy_mm": 10}),
        ("MOVE UP", {"dz_mm": 10}),
        ("MOVE DOWN", {"dz_mm": -10})
    ]

    # Il ciclo continua finché non viene attivato il segnale STOP.
    while not stop_event.is_set():

        # Scorriamo tutti i movimenti presenti nella lista.
        # nome contiene la descrizione del movimento.
        # movimento contiene i parametri dello spostamento.
        for nome, movimento in movimenti:

            # Prima di eseguire ogni movimento controlliamo se è stato
            # richiesto lo STOP.
            # Se il segnale è attivo, interrompiamo il ciclo FOR.
            if stop_event.is_set():
                break

            # Mostriamo nel terminale il nome del movimento in esecuzione.
            print(nome)

            # COMANDO REALE DA RIATTIVARE A SCUOLA:
            # run_action invia al braccio il movimento richiesto.
            # **movimento inserisce nel dizionario i parametri dello spostamento.
            # speed_pct indica la velocità percentuale impostata.
            # token serve per autorizzare il controllo del braccio.
            #
            # run_action("move_relative",
            #            {**movimento, "speed_pct": 20},
            #            token=token)
            #
            # wait_until_idle() aspetta che il movimento sia terminato.

            # A casa simuliamo la durata del movimento aspettando un secondo.
            # Questo non muove fisicamente il braccio.
            time.sleep(1)


# ============================================================
# FUNZIONE PRINCIPALE DEL PROGRAMMA
# ============================================================

def main():

    # Apriamo la prima webcam disponibile sul computer.
    camera = cv2.VideoCapture(0)

    # Controlliamo se la webcam è stata aperta correttamente.
    # Se non funziona, stampiamo un errore, la liberiamo e terminiamo.
    if not camera.isOpened():
        print("Impossibile aprire la webcam!")
        camera.release()
        return

    # Creiamo un segnale di STOP inizialmente disattivato.
    # Verrà utilizzato per comunicare al thread del braccio
    # quando deve interrompere i movimenti.
    stop_event = threading.Event()

    # Stampiamo le istruzioni iniziali nel terminale.
    print("================================")
    print("       SISTEMA AVVIATO")
    print("================================")
    print("Mostra un oggetto rosso per fermare il braccio.")
    print("Premi Q per uscire.")

    # Creiamo un thread separato che eseguirà la funzione ciclo_braccio.
    # Passiamo anche il segnale stop_event alla funzione.
    # In questo modo il braccio può lavorare mentre la webcam
    # continua a controllare le immagini.
    braccio = threading.Thread(
        target=ciclo_braccio,
        args=(stop_event,)
    )

    # Avviamo il thread del braccio.
    braccio.start()

    # Creiamo una variabile booleana che indica se è stato rilevato il rosso.
    # Inizialmente è False perché non abbiamo ancora individuato il colore.
    rosso_rilevato = False

    # Iniziamo il blocco TRY.
    # Il codice contenuto verrà eseguito normalmente.
    # Il blocco FINALLY, invece, verrà eseguito quando si esce dal TRY.
    try:

        # Continuiamo a controllare la webcam finché il thread del braccio
        # è ancora attivo.
        while braccio.is_alive():

            # Acquisiamo un'immagine dalla webcam.
            # ok indica se la lettura è riuscita.
            # frame contiene l'immagine acquisita.
            ok, frame = camera.read()

            # Se non siamo riusciti a leggere l'immagine,
            # stampiamo un errore e interrompiamo il ciclo.
            if not ok:
                print("Errore nella lettura della webcam!")
                break

            # Inviamo l'immagine alla funzione elabora_frame.
            # Questa controlla la presenza del rosso e restituisce:
            # frame = immagine originale con eventuali disegni;
            # maschera = immagine che evidenzia il colore rosso;
            # rosso_trovato = True se è stato individuato un oggetto rosso.
            frame, maschera, rosso_trovato = elabora_frame(frame)

            # Mostriamo sullo schermo le due immagini:
            # l'anteprima della webcam e la maschera del rosso.
            cv2.imshow("Anteprima", frame)
            cv2.imshow("Maschera del rosso", maschera)

            # Controlliamo se la funzione elabora_frame ha individuato
            # un oggetto rosso.
            if rosso_trovato:

                # Aggiorniamo la variabile indicando che il rosso è stato rilevato.
                rosso_rilevato = True

                # Stampiamo un messaggio nel terminale.
                print("\nROSSO RILEVATO!")

                # Interrompiamo il ciclo WHILE per passare alla fase di arresto.
                break

            # Controlliamo se è stato premuto un tasto sulla tastiera.
            # waitKey(1) attende 1 millisecondo.
            # & 0xFF permette di ottenere il valore del tasto premuto.
            tasto = cv2.waitKey(1) & 0xFF

            # Se viene premuto Q, q oppure ESC (codice 27),
            # interrompiamo manualmente il programma.
            if tasto in (ord("q"), ord("Q"), 27):
                print("\nUSCITA MANUALE!")
                break

    # Il blocco FINALLY viene eseguito quando si esce dal TRY,
    # anche se si verifica un errore o viene utilizzato BREAK.
    finally:

        # Attiviamo il segnale STOP.
        # Il thread del braccio potrà così accorgersi che deve fermarsi.
        stop_event.set()

        # Mostriamo i messaggi di arresto nel terminale.
        print("\nSTOP")
        print("Arresto dei movimenti...")

        # Aspettiamo che il thread del braccio termini completamente.
        # In questo modo non proseguiamo con la chiusura mentre
        # il thread sta ancora eseguendo il suo ciclo.
        braccio.join()

        # Dopo l'arresto richiediamo il ritorno alla posizione HOME.
        # Per ora viene solamente stampato il messaggio.
        print("GO HOME")

        # Comandi reali da riattivare quando si utilizzerà il simulatore:
        # run_action("go_home", token=token)
        # wait_until_idle()

        # Stampiamo i messaggi di conclusione.
        print("Ritorno alla posizione HOME completato.")
        print("PROGRAMMA TERMINATO.")

        # Liberiamo la webcam, così potrà essere utilizzata nuovamente.
        camera.release()

        # Chiudiamo tutte le finestre aperte da OpenCV.
        cv2.destroyAllWindows()


# ============================================================
# AVVIO DEL PROGRAMMA
# ============================================================

# Controlliamo che il file sia stato avviato direttamente
# e non importato come modulo da un altro programma.
if __name__ == "__main__":

    # Se la condizione è vera, avviamo la funzione principale.
    main()