# ArmAI — Manuale utente

Questo manuale spiega come usare il braccio ArmAI ogni giorno dalla WebApp. È scritto per chi
usa il braccio, non per chi lo programma. Le scelte tecniche sono nei documenti di
`docs/decisioni/`.

> **Regola d'oro:** tieni sempre una mano vicina all'**interruttore dei servo**. Il software
> ferma il braccio, ma solo l'interruttore toglie davvero la potenza.

---

## 1. Cosa serve sapere prima

- **Il braccio non sa dove si trova.** I servo non dicono la loro posizione: la WebApp mostra la
  posizione **comandata**, cioè dove il braccio *dovrebbe* essere. Se il braccio viene spinto,
  urtato o perde potenza, la WebApp non se ne accorge.
- **La posa di riposo («H»)**: spalla verticale, avambraccio orizzontale, pinza verso il basso.
  Ogni accensione parte da lì. Il braccio **non sta su da solo** in H: va tenuto a mano finché
  i servo non ricevono il segnale.
- **Le guardie**: ogni movimento viene controllato prima di partire (limiti dei giunti, tavolo,
  base, zone vietate, raggio massimo). Se un movimento non è ammesso il braccio **non si muove** e
  la WebApp dice perché, con la sigla della guardia in rosso (G1, G2…).
- **Il controllo**: può comandare una persona alla volta. Premi **«Prendi il controllo»** e scrivi
  il PIN. Chi guarda senza controllo vede tutto e può sempre premere STOP.

## 2. Aprire la WebApp

Dal PC o dal tablet, nella stessa rete del Raspberry Pi:
- **Braccio reale:** `http://<nome-del-pi>.local:8000` (servizio `armai`, parte da solo all'avvio del Pi).
- **Simulatore studenti (se attivo sul Pi):** `http://<nome-del-pi>.local:8001` (servizio `armai-sim`,
  completamente separato dal braccio reale e con un proprio PIN; modifiche a pose, sequenze o zone
  non toccano mai il braccio reale). In alternativa puoi avviare una simulazione privata sul tuo PC
  con `uv run armai serve --sim` su `http://127.0.0.1:8000`.

## 3. Accensione (in due tempi)

1. **Interruttore dei servo spento.**
2. Metti il braccio **a mano** nella posa di riposo H e tienilo.
3. Premi **«Segnale ai servo…»** e conferma: i servo ricevono la posa di riposo ma non hanno
   ancora potenza.
4. **Accendi l'interruttore dei servo.** Il braccio resta fermo in H (non scatta): ora puoi
   lasciarlo.
5. Premi **«Accendi…»** e conferma che il braccio è nel riposo: i servo si attivano uno alla
   volta e il braccio va lentamente nella posa **home**. Lo stato diventa **PRONTO**.

Perché in due tempi: se dai potenza ai servo senza segnale, la spalla può scattare di colpo.

## 4. Spegnimento

- **«Parcheggia…»**: il braccio va in home, poi nel riposo H. I servo **restano accesi** e lo
  tengono (la WebApp mostra **SPENTO**, ma il braccio è alimentato: vedi sotto).
- Per spegnere davvero: **tieni l'avambraccio**, spegni l'**interruttore**, poi premi
  **«Spegni i servo…»** e conferma.

### SPENTO con i servo accesi

Dopo un parcheggio la WebApp dice «Servo con il segnale del riposo»: lo stato è SPENTO (nessun
movimento possibile) ma i servo hanno potenza e tengono il braccio in H. È voluto: il riposo non
sta su da solo e altrimenti il braccio cadrebbe. Da qui puoi riaccendere con «Accendi…» o
spegnere con la procedura sopra.

### Parcheggio automatico

Se per **10 minuti** nessuno manda comandi, il braccio si parcheggia da solo (guardia G11), per
non lasciare i servo sotto sforzo. **Un minuto prima** la WebApp mostra «Parcheggio automatico
tra … s»: se stai misurando o lavorando vicino al braccio premi **«Resta pronto»**.

## 5. STOP ed E-STOP

| | Cosa fa | Come |
|---|---|---|
| **STOP** | Il braccio rallenta e si ferma dove si trova, i servo restano accesi | Pulsante rosso grande, oppure **Spazio** o **Esc** sulla tastiera. Funziona per chiunque, anche senza il controllo |
| **E-STOP** (software) | Spegne subito tutte le uscite: **il braccio cade** | Pulsante «E-STOP», chiede conferma |
| **Interruttore dei servo** | Toglie la potenza: il braccio cade | A mano |

Dopo uno STOP il movimento interrotto **non riprende**: premi «Riprendi» e manda un nuovo
comando. Se il braccio è già spento, Spazio dice solo «Braccio già spento».

### Dopo aver spento l'interruttore di colpo (E-STOP hardware)

Il chip dei servo continua a mandare l'ultima posa. Se riaccendi l'interruttore così, **tutti i
servo scattano** verso quella posa. Quindi, nell'ordine:

1. premi l'**E-STOP software** (spegne le uscite);
2. riarma l'interruttore;
3. rimetti il braccio nel riposo e ripeti l'accensione dal punto 1 del capitolo 3.

## 6. Muovere il braccio

- **Giunti**: slider, pulsanti ＋/− (tieni premuto per il movimento continuo, oppure passi di 1, 5,
  10) e il valore numerico (scrivi e premi Invio).
- **Cartesiano**: sposta la punta della pinza in X (avanti), Y (sinistra), Z (in alto).
- **Vista 3D**: «Trascina TCP» o «Punta sul tavolo» mostrano prima un **fantasma** (verde se il
  movimento è ammesso, rosso con il motivo se no); il braccio si muove solo con **«Esegui»**.
- **«Anteprima prima di eseguire»**: se la spunti, anche Giunti e Cartesiano mostrano prima il
  fantasma.
- **Velocità dei comandi** e **override** (in alto) riducono la velocità di tutto.

## 7. Pose

Una posa è una posizione del braccio salvata con un nome.

- Porta il braccio dove vuoi, scrivi un nome (minuscole, cifre e «_») e premi **«Salva la posa
  corrente»**. Il server controlla che la posa rispetti le guardie.
- **«Vai»** porta il braccio nella posa (con tutti i controlli di sicurezza).
- **home** e **rest** vengono dalla configurazione e non si cambiano.
- Sul Pi c'è la posa `ripetibilita_f7b`, usata per il collaudo: è un esempio, si può cancellare.
- Se una posa è usata da una sequenza, cancellarla chiede una conferma in più: la sequenza
  non si potrà eseguire finché non la correggi.

## 8. Sequenze

Una sequenza è una lista di passi eseguiti uno dopo l'altro: andare in una posa, impostare dei
giunti, aprire o chiudere la pinza, aspettare.

- **Nuova sequenza** apre l'editor. Aggiungi passi con **+ Posa**, **+ Posa corrente** (registra
  dove si trova ora il braccio: il «teach»), **+ Pinza**, **+ Pausa**. Con ↑ ↓ cambi l'ordine,
  con ✕ togli un passo. Ogni passo ha la sua velocità.
- **Teach dal jog**: muovi il braccio (giunti, cartesiano, 3D), poi **+ Posa corrente**. Oppure,
  con l'editor aperto, salva una posa nella scheda Pose: viene aggiunta anche alla sequenza.
- **Anteprima** mostra il percorso nella vista 3D e quanto dura. Una sequenza non salvata si può
  solo vedere: per eseguirla salvala.
- **Esegui** (con le **Ripetizioni** scelte): prima di muovere, il server controlla **tutta** la
  sequenza. Se anche un solo passo non è ammesso il braccio non si muove e l'avviso dice quale.
- **STOP** interrompe la sequenza; non riprende da dove era.
- Un agente AI collegato (in futuro) può eseguire le sequenze salvate, ma non crearle né
  modificarle.

### Esportare e importare

In fondo alla scheda Sequenze: **«Esporta pose e sequenze»** scarica un file YAML;
**«Importa…»** lo carica. Prima di scrivere, il server controlla tutto e la WebApp mostra cosa è
nuovo e cosa verrebbe **sostituito**: senza la tua conferma non sovrascrive niente. Utile per una
copia di sicurezza o per portare le sequenze dal Pi al PC.

## 9. Zone vietate

Nella scheda **Zone vietate** disegni le zone dove il braccio non deve mai entrare (scacchiera 2D
da 1 cm o cubi 3D da 1 cm³). Si salvano solo a braccio **spento**, dopo «Verifica». Con due dita
sul tablet si sposta e ingrandisce la vista senza disegnare.
Ogni piano di lavoro (capitolo 13) ha le sue zone: si modificano quelle del piano attivo.

## 9 bis. Oggetti simulati (solo in simulazione)

Con `armai serve --sim` sul tavolo ci sono dei **parallelepipedi colorati** (il file
`config/sim_objects.yaml`; lo scenario pronto ha tre cubetti da 25 mm per il tris e una barretta).
Il riquadro **Oggetti simulati**, sotto lo stato, dice dove sta ciascuno; passando il mouse sopra
un oggetto nella vista 3D ne compare il nome.

- **Prendere:** apri la pinza più del lato da stringere, porta la punta della pinza **dentro**
  l'oggetto (per esempio al suo centro) e chiudi. Le dita si fermano sull'oggetto e da lì lo
  porta con sé. Se le dita sono storte rispetto all'oggetto stringono la sua larghezza in
  diagonale (più grande): ruota il polso per allinearle.
- **Lasciare:** riapri la pinza. L'oggetto si raddrizza e cade sulla cosa più alta sotto di sé:
  il tavolo, la piastra o un altro oggetto (si possono **impilare**).
- **Rimetti a posto gli oggetti** (serve il controllo, a braccio fermo) li riporta tutti al posto
  di partenza, cioè allo **scenario salvato**.

**Il braccio non attraversa gli oggetti** (F13b): ogni comando che li toccherebbe è rifiutato
prima di partire, con il fantasma rosso e il nome dell'oggetto («la pinza contro «Cubo blu»»).
Vale per movimenti, sequenze, jog (si ferma davanti all'oggetto), accensione e parcheggio.

- La pinza ha la sua **forma misurata** (F14b): due dita sottili (9 mm), gli snodi dietro le dita
  e il palmo con il servo, più 1 mm di margine. Le **dita aperte** possono stare intorno a un
  oggetto solo se ci entra: pinza più aperta della sua larghezza e oggetto **in mezzo** alle
  dita. Con la pinza chiusa, o di lato, l'oggetto è un ostacolo anche per le dita; snodi e palmo
  non lo attraversano mai. Così si prende un pezzo da una scacchiera a 20 mm di passo, purché
  le dita aperte non tocchino i vicini (apri appena più del pezzo).
- L'**oggetto tenuto** fa parte del braccio: non può entrare nel tavolo, nella base, nelle zone
  vietate o in un altro oggetto. **Appoggiarlo** sul tavolo o sopra un altro oggetto si può (è
  ammesso 1 mm di contatto); se è inclinato, lascialo qualche millimetro più in alto e cade dritto.
- Non si prende un oggetto che ne ha **altri sopra** (prendi prima quelli in cima), e non si
  lascia cadere un oggetto in una **zona vietata**.
- Gli oggetti dello scenario pronto sono vicini (1 cm): dopo averne preso uno **sollevalo in
  verticale** prima di spostarlo di lato, altrimenti il dorso delle dita tocca quello accanto.
- **Rimetti a posto** è rifiutato se un oggetto tornerebbe dentro il braccio fermo: sposta prima
  il braccio.

Con il braccio vero gli oggetti simulati non ci sono e le guardie sono quelle di sempre.

### Posizioni con nome sul piano (solo in simulazione)

Nella barra della vista 3D l'interruttore **Posizioni** mostra sul piano i segni e i nomi di un
insieme salvato in `sim_positions/` (per esempio `tris_basso` sul piano basso o
`scacchiera_rialzato` con scacchiera 8×8 e parcheggi sul piano rialzato): ciano se la posizione è
libera, ambra se occupata. Le posizioni sono solo riferimenti grafici e dati, mai guardie.

Nella scheda **Oggetti**, scegliendo un insieme di posizioni puoi aggiungere un nuovo oggetto
direttamente con **Aggiungi in posizione** oppure spostare l'oggetto selezionato con **Metti in
posizione** (usando coordinate esatte e l'eventuale `yaw_deg` della posizione; il server controlla
comunque tutte le regole di posa e mostra il motivo se la posa non è ammessa). Per generare nuovi
insiemi o verificare la raggiungibilità in `dry_run`: `uv run python tools/posizioni.py --help`
(`verifica` vuole `--url` di un simulatore con il piano dell'insieme).

### Sequenze di mosse (solo in simulazione)

Una **sequenza-mosse** (file in `sim_moves/`) dice come sono disposti i pezzi all'inizio e quali
spostare, da una posizione con nome a un'altra. Il server la **verifica** tutta e dice la prima
mossa che non si può fare, con il motivo; poi la **esegue** una mossa alla volta, e lo STOP la
ferma senza ripresa. Si usa dalla scheda **Mosse** della WebApp, da API (`docs/api.md`) o con lo
script.

**La scheda «Mosse»** (c'è solo con il server in simulazione):

1. **Scegli la sequenza** nella libreria: sotto compaiono l'insieme di posizioni, la disposizione
   iniziale e il numero di mosse. Un file non valido è in elenco, spento, con il motivo.
2. **Verifica** (non muove nulla e non serve il controllo): le mosse fattibili diventano verdi fino
   alla prima rossa, che mostra il motivo del server. Nella vista 3D un anello rosso segna la
   partenza, uno viola l'arrivo, e un contorno il pezzo, dov'è adesso. Toccando una mossa si
   evidenzia quella. Durante una verifica lunga c'è «STOP: annulla la verifica» (è lo STOP vero:
   il braccio resta fermato).
3. **Metti la disposizione iniziale** (con il controllo, a braccio fermo e pinza vuota): sostituisce
   gli oggetti del mondo; lo scenario salvato non cambia («Rimetti a posto» torna a quello). Se ci
   sono modifiche dell'editor degli oggetti non salvate, prima chiede.
4. **Esegui tutto** o **Esegui la mossa N** (con il controllo e il braccio pronto). Ogni mossa
   mostra «in attesa», «in corso», «fatta» o «fermata» con il motivo. **STOP, Spazio ed Esc** la
   fermano: **non riprende da sola**; premi «Riprendi», rimetti la disposizione e rifai partire.

Con il simulatore avviato sul piano dell'insieme (`armai serve --sim --piano rialzato`):

```powershell
uv run python tools/sequenze_mosse.py verifica scacchi_partenza --url http://127.0.0.1:8000
```

Gli esempi sono `scacchi_partenza` (32 pezzi, piano rialzato) e `tris_apertura` (piano basso).
`scacchi_partenza` **si ferma alla prima mossa**: con la pinza verticale (pitch −90°) il polso
dovrebbe andare oltre il suo limite, e nessun altro pitch apre tutta la scacchiera (ADR 030).
`tris_apertura` passa **4 mosse su 4** con `pitch_deg: auto`: il server sceglie per ogni mossa un
pitch di presa e uno di posa, e la scheda li mostra accanto alla mossa insieme all'inclinazione del
pezzo al rilascio (ADR 031). Per prendere pile di pezzi alza anche `transit_height_mm`.

**Inclinazione al rilascio.** Con presa e posa a pitch diversi il pezzo arriva inclinato. Il
limite è `max_tilt_deg` (predefinito **10°**, `tris_apertura` usa 20°) e, comunque, l'angolo a cui
il pezzo si ribalterebbe meno 5° (per un pezzo 15 × 30 sono 21,6°; per uno 10 × 30, 13,4°). Una
mossa oltre il limite è rossa con il motivo. Il simulatore rimette sempre in piedi il pezzo: sul
braccio vero un pezzo inclinato può spostarsi o cadere, va provato prima.

### Costruire gli oggetti: la scheda «Oggetti»

In simulazione c'è la scheda **Oggetti** (accanto a «Zone vietate»): la vista 3D diventa l'editor
degli oggetti. Serve il controllo e il braccio fermo (spento, pronto o fermato), con la pinza vuota.

- **Aggiungi:** scegli le misure (cubetto del tris da 25 mm, cubo da 30 o 40 mm, barretta
  20×20×60 sdraiata o in piedi, scatolina), il colore e, se vuoi, l'etichetta; poi tocca il
  tavolo o la piastra. Toccando la faccia di un oggetto ne metti un altro **sopra** (impilato).
  L'altezza la decide il server: l'oggetto si appoggia sulla cosa più alta sotto di lui.
- **Seleziona e sposta:** tocca un oggetto e trascinalo. Mentre lo trascini compare un box
  **verde** se lì può stare, **rosso** con il motivo sotto la vista se no (fuori dal tavolo,
  sopra un altro oggetto, dentro una zona vietata, addosso al braccio, in bilico su un oggetto
  più piccolo...). Lasciandolo il server lo sposta davvero, o lo rifiuta dicendo perché.
  «Aggancia alla griglia da 1 cm» (acceso di partenza) arrotonda la posizione al centimetro.
- **Ruota** di 15° con «⟲ 15°» / «⟳ 15°» o con il tasto **R** (Maiusc+R al contrario);
  **Duplica** mette una copia accanto; **Elimina** (o il tasto Canc) lo toglie; nel riquadro si
  cambiano anche etichetta, colore, lati, centro e rotazione («Applica»). Un oggetto con un
  altro sopra non si sposta né si elimina: prima togli quello sopra.
- **Annulla / Ripeti** (Ctrl+Z / Ctrl+Y) disfano e rifanno le modifiche fatte qui. Se il mondo
  cambia per altri motivi (il braccio prende un oggetto, «Rimetti a posto», un altro browser) la
  cronologia si azzera.
- Sul tablet: un dito tocca e trascina gli oggetti, **due dita** spostano e ingrandiscono la
  vista; con **«Ruota vista»** un dito ruota la vista senza toccare gli oggetti.

Le modifiche cambiano subito il mondo **attuale**, ma la disposizione di partenza (quella di
«Rimetti a posto» e del riavvio del server) è lo **scenario**: **«Salva come scenario»** lo
verifica (gli oggetti devono stare sul tavolo, non dentro le zone vietate né addosso al braccio
al riposo) e lo salva, con una copia di quello vecchio; **«Carica scenario»** rimette gli oggetti
come nello scenario salvato.

**Scenari con nome:** sotto, «Scenari con nome» tiene più disposizioni (per esempio «tris» e
«impila»). Scrivi un nome e premi **«Salva con nome»**: la disposizione attuale diventa uno
scenario con quel nome **e** lo scenario di partenza (se il nome c'è già la WebApp chiede se
sostituirlo). Scegli uno scenario dall'elenco e premi **«Carica»**: gli oggetti si mettono come
in quello scenario, che diventa lo scenario di partenza («Rimetti a posto» e il riavvio tornano
lì). **«Elimina scenario»** lo toglie dall'elenco (il server ne tiene una copia). Nell'elenco
«di partenza» indica lo scenario uguale a quello di partenza.

Finché non salvi compare «Modifiche non salvate nello scenario» e
uscendo dalla scheda (o chiudendo la pagina) la WebApp chiede cosa fare. Se due persone
modificano insieme, vince la prima: l'altra riceve «cambiati nel frattempo» e riprova sulla vista
aggiornata. L'assistente AI non può modificare gli oggetti, solo leggerli.

## 10. Registro dei comandi

La scheda **Registro** mostra gli ultimi comandi: chi (un identificativo, non il nome), cosa,
quando e com'è andata (in rosso i rifiutati). Puoi filtrare per «Chi» e «Cosa». È solo da
leggere.

## 11. Se il braccio si affloscia

Se il braccio cade o si affloscia mentre la WebApp dice PRONTO:

1. **Spegni l'interruttore dei servo** (tenendo il braccio se puoi).
2. Premi l'**E-STOP software**.
3. Controlla i **fili di alimentazione dei servo** sul morsetto della scheda PCA9685 (il filo di
   massa è già uscito una volta) e il **cavo tra il Pi e la PCA9685**: porta anche
   l'alimentazione del chip, se si stacca il chip smette di mandare il segnale e il braccio cade.
   Se il roll del polso non risponde, guarda il suo cavo.
4. Rifai l'accensione in due tempi (capitolo 3).

La WebApp non può accorgersene da sola: i servo non mandano indietro nessuna informazione.

## 12. Quanto è preciso

- La punta della pinza arriva **entro circa 1 cm** dal punto chiesto nella zona di lavoro sopra
  la piastra; tornando nello stesso punto la dispersione è di **2–3 mm**.
- Ogni giunto ha un po' di **gioco** (la base circa 8–10°): per arrivare precisi, arriva ai punti
  sempre dallo stesso verso.
- Con il braccio molto sporto o la pinza orizzontale il braccio **cede sotto il proprio peso**:
  aspettati qualche millimetro o centimetro in più.
- La punta non scende sotto pochi millimetri dal tavolo (guardia G2).
- Nella vista 3D il braccio in riposo appare un po' inclinato in avanti (~9°): è un limite noto
  del modello, non un guasto.
- La pinza non sente la forza: «chiudi» chiude a una larghezza un po' minore dell'oggetto.

## 13. Tavolo o piano rialzato

> **Allenarsi sul simulatore con il foglio.** Nella vista 3D, spunta **«Foglio di lavoro»**:
> compare sul tavolo il foglio di `docs/fogli/` che scegli dal menu (A3 o A4, piano basso o
> rialzato, tris o scacchiera; i «lite» sono i primi), in scala 1:1 e nel punto dove lo
> appoggerai sul tavolo vero. Si vede dove cadono le caselle e le crocette rispetto al braccio e
> agli oggetti simulati. È solo un disegno: non limita il braccio. Se scegli un foglio dell'altro
> piano compare un avviso (il foglio si vede lo stesso).

Il braccio può lavorare su due piani diversi (ADR 026):

- **basso**: si lavora sul **tavolo**, 35 mm sotto la piastra di plexiglass. È il piano
  predefinito;
- **rialzato**: intorno alla piastra è appoggiato un piano **alto quanto il plexiglass**. La
  pinza lavora 35 mm più in alto e il braccio arriva molto più lontano.

Il server deve sapere su quale piano si lavora, perché la guardia G2 (il tavolo) cambia.

> **Attenzione:** con il piano rialzato montato il server **deve** essere sul piano «rialzato».
> Sul piano «basso» lascerebbe scendere la pinza dentro il piano. Il contrario è innocuo: sul
> piano «rialzato» senza il piano montato la pinza si ferma 2 mm sopra il plexiglass e non
> arriva al tavolo.

**Cambiare piano** (con il braccio **parcheggiato**, stato SPENTO), dal PC:

```powershell
bash tools/deploy_pi.sh --piano-rialzato
```

```powershell
bash tools/deploy_pi.sh --piano-basso
```

Lo script scrive il piano sul Pi (`config/piano.conf`) e riavvia il servizio; se il braccio non è
spento rifiuta. Il piano attivo si legge con `bash tools/deploy_pi.sh --stato` e nel log
all'avvio («Piano di lavoro: …»). Il servizio installato prima di questa funzione va reinstallato
una volta con `--installa-servizio`.

Dopo il cambio:
- **le zone vietate** sono separate per piano (un ostacolo sul piano rialzato sta più in alto);
- **pose e sequenze** sono comuni: quelle salvate sul tavolo, troppo basse per il piano
  rialzato, vengono rifiutate dalle guardie senza muovere il braccio;
- **i fogli di lavoro** sono diversi: per il piano rialzato si stampano quelli con `_rialzato`
  nel nome (`docs/fogli/`).

Sul PC, una simulazione sul piano rialzato: `uv run armai serve --sim --piano rialzato`.
