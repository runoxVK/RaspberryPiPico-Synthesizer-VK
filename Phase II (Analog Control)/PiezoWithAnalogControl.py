import machine
import utime

# ── Pin setup ─────────────────────────────────────────────
PIEZO_PIN  = 15
BTN_PINS   = [2, 3, 4, 5, 6, 7, 8]  # 7 buttons, last on GP8

adc_pitch  = machine.ADC(26)  # GP26 — semitone shift
adc_octave = machine.ADC(27)  # GP27 — octave select
adc_tone   = machine.ADC(28)  # GP28 — duty cycle / timbre

pwm     = machine.PWM(machine.Pin(PIEZO_PIN))
buttons = [machine.Pin(p, machine.Pin.IN, machine.Pin.PULL_UP) for p in BTN_PINS]

# ── Base notes: C4 major scale + B4 on 7th key ────────────
BASE_NOTES = {
    0: 261.63,  # C4
    1: 293.66,  # D4
    2: 329.63,  # E4
    3: 349.23,  # F4
    4: 392.00,  # G4
    5: 440.00,  # A4
    6: 493.88,  # B4  ← GP8, 7th key
}

# ── Stepped knob definitions ───────────────────────────────
# Pitch: semitone steps (-3 to +3 semitones, 7 steps)
# Each semitone = multiply freq by 2^(n/12)
PITCH_STEPS = [-3, -2, -1, 0, 1, 2, 3]  # semitones
PITCH_RATIOS = [2 ** (s / 12) for s in PITCH_STEPS]
PITCH_LABELS = ["-3", "-2", "-1", " 0", "+1", "+2", "+3"]

# Octave: 5 discrete octave multipliers
OCTAVE_STEPS  = [0.25, 0.5, 1.0, 2.0, 4.0]
OCTAVE_LABELS = ["-2", "-1", " 0", "+1", "+2"]

# Tone: 5 duty cycle levels (thin → full → reedy)
TONE_STEPS  = [5000, 16384, 32768, 49152, 60000]  # out of 65535
TONE_LABELS = ["Thin", "Soft", "Full", "Warm", "Reed"]

# ── Helpers ───────────────────────────────────────────────
def read_pot(adc):
    """Average 8 reads to reduce ADC noise."""
    return sum(adc.read_u16() for _ in range(8)) // 8

def stepped(raw, steps):
    """Map a 0–65535 ADC value to a discrete step index."""
    n = len(steps)
    idx = (raw * n) // 65536  # 65536 ensures raw=65535 stays in last bucket
    return min(idx, n - 1)

def play_note(freq, duty):
    pwm.freq(max(20, min(20000, int(freq))))
    pwm.duty_u16(duty)

def stop():
    pwm.duty_u16(0)

# ── Main loop ─────────────────────────────────────────────
print("Phase III running — 7 keys, stepped knobs")
last_debug = ("", "", "")

while True:
    raw_pitch  = read_pot(adc_pitch)
    raw_octave = read_pot(adc_octave)
    raw_tone   = read_pot(adc_tone)

    p_idx = stepped(raw_pitch,  PITCH_RATIOS)
    o_idx = stepped(raw_octave, OCTAVE_STEPS)
    t_idx = stepped(raw_tone,   TONE_STEPS)

    pitch_ratio  = PITCH_RATIOS[p_idx]
    octave_mult  = OCTAVE_STEPS[o_idx]
    duty         = TONE_STEPS[t_idx]

    # Print knob state to REPL whenever it changes (useful for tuning)
    debug = (PITCH_LABELS[p_idx], OCTAVE_LABELS[o_idx], TONE_LABELS[t_idx])
    if debug != last_debug:
        print(f"Pitch: {debug[0]} st | Octave: {debug[1]} | Tone: {debug[2]}")
        last_debug = debug

    # Collect ALL pressed buttons
    pressed = [i for i, btn in enumerate(buttons) if btn.value() == 0]

    if not pressed:
        stop()
    else:
        # Geometric mean across all pressed notes — works for any number of keys
        product = 1.0
        for i in pressed:
            product *= BASE_NOTES[i]
        geo_mean = product ** (1.0 / len(pressed))
        final_freq = geo_mean * pitch_ratio * octave_mult
        play_note(final_freq, duty)

    utime.sleep_ms(10)