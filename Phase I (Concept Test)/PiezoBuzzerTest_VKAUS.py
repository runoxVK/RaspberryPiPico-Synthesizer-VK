from machine import Pin, PWM
import time

# --- C Major Scale Frequencies (Hz) ---
#Using a dictionary
NOTES = {
    'C4': 261.63,
    'D4': 293.66,
    'E4': 329.63,
    'F4': 349.23,
    'G4': 392.00,
    'A4': 440.00,
    'B4': 493.88,
}

NOTE_LIST = ['C4', 'D4', 'E4', 'F4', 'G4', 'A4', 'B4']

# --- Pin Assignments ---
buzzer  = PWM(Pin(15))
buttons = [Pin(p, Pin.IN, Pin.PULL_UP) for p in [2, 3, 4, 5, 6, 7, 8]]

def combined_freq(pressed_notes):
    """
    Compute a single blended frequency from all pressed notes.

    Method: geometric mean of the frequencies.
    The geometric mean preserves musical interval relationships better
    than a simple arithmetic mean — it sits proportionally between
    notes rather than just numerically between them.

        Example:
      C4 (261.63) + G4 (392.00) → geometric mean ≈ 320 Hz  (roughly E4)
      C4 (261.63) + E4 (329.63) + G4 (392.00) → ≈ 327 Hz  (near E4, the 'heart' of a C major chord)
    """
    product = 1.0
    for n in pressed_notes:
        product *= NOTES[n]
    return product ** (1.0 / len(pressed_notes))

def play(freq):
    buzzer.freq(int(freq))
    buzzer.duty_u16(32768)

def stop():
    buzzer.duty_u16(0)

print("Ready. Press one or more buttons!")

last_combo = None

while True:
    pressed = [NOTE_LIST[i] for i, b in enumerate(buttons) if b.value() == 0]

    if not pressed:
        stop()
        last_combo = None
    else:
        combo = tuple(pressed)
        if combo != last_combo:          # Only update buzzer when input changes
            freq = combined_freq(pressed)
            label = " + ".join(pressed)
            print(f"{label}  →  {freq:.2f} Hz")
            play(freq)
            last_combo = combo

    time.sleep_ms(10)