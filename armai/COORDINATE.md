# Coordinate, giunti e orientamento (guida applicativa)

Riferimento sintetico delle convenzioni geometriche usate dalle API di ArmAI. Tutte le lunghezze
sono in **millimetri (mm)** e tutti gli angoli in **gradi (°)**. La pinza si comanda in **apertura
(mm)** (`0` = chiusa).

Le posizioni lette da `GET /state` sono sempre quelle **comandate**, non misurate da sensori.

---

## 1. Sistema di riferimento (frame base)

Terna destrorsa solidale al piano di lavoro:

- **Origine `(0, 0, 0)`**: sull'asse di rotazione della base, alla quota della **superficie
  superiore del plexiglass** su cui poggia il braccio.
- **X**: in avanti (direzione del braccio con `base = 0°`).
- **Y**: a sinistra (guardando lungo `+X`).
- **Z**: in alto.

```text
   Vista dall'alto (Z esce dal foglio)          Vista laterale da destra (Y entra nel foglio)

              Y ▲                                     Z ▲
                │      ✕ TCP                            │
                │    ╱                                  │
                │  ╱  base > 0                          │
                │╱ ⟲ (antiorario)                       │
   ─────────────O──────────► X                ──────────O──────────► X
                │                             ▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒  plexiglass (z = 0)
```

**Quote di riferimento utili sul piano di lavoro:**
- superficie del plexiglass sotto la base: **`z = 0 mm`**;
- piano del tavolo circostante (sotto lo spessore del plexiglass): **`z ≈ -35 mm`**;
- quota minima raggiungibile dalla punta della pinza (TCP) senza violare limiti o guardie:
  **`z ≈ -25 mm`** (circa 10 mm sopra il tavolo).

---

## 2. Giunti: nome, zero e verso positivo

| Giunto | Nome API | `0°` | Verso positivo (`> 0`) |
|---|---|---|---|
| J1 | `base` | braccio verso `+X` | rotazione **antioraria** vista dall'alto (verso `+Y`) |
| J2 | `shoulder` | braccio orizzontale in avanti | il braccio **sale** |
| J3 | `elbow` | avambraccio allineato al braccio | l'avambraccio ruota **verso l'alto** rispetto al braccio |
| J4 | `wrist_pitch` | pinza allineata all'avambraccio | la pinza ruota **verso l'alto** rispetto all'avambraccio |
| J5 | `wrist_roll` | dita che chiudono perpendicolari al piano del braccio | rotazione destrorsa attorno all'asse della pinza (oraria guardando dal polso verso le dita) |
| J6 | `gripper_mm` | pinza chiusa (`0 mm`) | apertura crescente in millimetri |

Gli angoli di `shoulder`, `elbow` e `wrist_pitch` sono **relativi** al segmento precedente
(`shoulder` è relativo all'orizzontale). Quindi:

- inclinazione del braccio sull'orizzontale: `q_shoulder`
- inclinazione dell'avambraccio: `q_shoulder + q_elbow`
- **inclinazione della pinza (`pitch_deg`)**: `pitch_deg = q_shoulder + q_elbow + q_wrist_pitch`

---

## 3. Posa cartesiana (`x_mm`, `y_mm`, `z_mm`, `pitch_deg`, `roll_deg`)

Il **TCP** (*Tool Center Point*) è il punto centrale tra i polpastrelli della pinza. Una posa
cartesiana è descritta da 5 valori:

- **`x_mm`, `y_mm`, `z_mm`**: posizione del TCP nel frame base (mm).
- **`pitch_deg`**: inclinazione della pinza rispetto all'orizzontale, misurata nel piano verticale
  del braccio:
  - `-90°` → pinza verticale verso il **basso** (presa dall'alto);
  - `0°` → pinza **orizzontale** in avanti;
  - `+90°` → pinza verticale verso l'**alto**.
- **`roll_deg`**: rotazione della pinza attorno al proprio asse (`wrist_roll`).

### Pitch libero vs pitch fissato

- In `move_to` e `move_linear`, se **ometti `pitch_deg`**, il server sceglie automaticamente il
  primo pitch raggiungibile e sicuro partendo dalla presa dall'alto (`-90°`, `-85°`, …).
- Per discese verticali prevedibili (es. pick-and-place), conviene **fissare `pitch_deg`**
  (ad esempio `-80°` o `-90°`) e validare prima il target con `dry_run=True`.

### Allineamento della pinza nella presa dall'alto (`pitch_deg = -90°`)

A `roll_deg = 0°` le dita chiudono perpendicolarmente al piano verticale del braccio. Quando la
pinza scende dall'alto (`pitch_deg = -90°`), la direzione orizzontale lungo cui le dita si chiudono
ha azimut (antiorario da `+X`):

```text
azimut_chiusura = base + 90° - roll_deg
```

Per allineare le dita a un oggetto la cui direzione di presa ha azimut `yaw` sul tavolo:

```text
roll_deg = base + 90° - yaw
```

(riportato nell'intervallo `[-90°, 90°)` grazie alla simmetria della pinza).

---

## 4. Limiti, configurazioni e zone vietate

- **Configurazioni valide:** la cinematica inversa produce solo configurazioni "in avanti" (il TCP
  rimane davanti all'asse della base nel piano del braccio). I limiti effettivi di ogni giunto e le
  zone vietate attive sul server si leggono in qualsiasi momento con `GET /api/v1/config`.
- **Spazio raggiungibile:** campionabile con `GET /api/v1/workspace?step_mm=20` oppure verificabile
  puntualmente con `?dry_run=true` su `move_to` / `move_linear` (senza muovere il braccio e senza
  prendere il controllo).
- **Zone vietate (`GET /api/v1/keepout`):** definite su una griglia di cubi da **10 mm × 10 mm ×
  10 mm** allineata al frame base (con `x, y` in `[-400, 400]` mm e `z` in `[-40, 450]` mm).
