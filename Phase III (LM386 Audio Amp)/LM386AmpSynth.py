import machine
import utime

# ── Pin setup ─────────────────────────────────────────────
PWM_PIN  = 15
BTN_PINS = [2, 3, 4, 5, 6, 7, 8]  # 7 buttons

adc_pitch  = machine.ADC(26)  # GP26 — semitone shift
adc_octave = machine.ADC(27)  # GP27 — octave select
adc_tone   = machine.ADC(28)  # GP28 — duty cycle / timbre

pwm     = machine.PWM(machine.Pin(PWM_PIN))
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
PITCH_STEPS  = [-3, -2, -1, 0, 1, 2, 3]  # semitones
PITCH_RATIOS = [2 ** (s / 12) for s in PITCH_STEPS]
PITCH_LABELS = ["-3", "-2", "-1", " 0", "+1", "+2", "+3"]

OCTAVE_STEPS  = [0.25, 0.5, 1.0, 2.0, 4.0]
OCTAVE_LABELS = ["-2", "-1", " 0", "+1", "+2"]

# Pulled back from piezo values — avoids clipping through the LM386
# Tune these by ear; lower values = cleaner tone at high volume
TONE_STEPS  = [3000, 10000, 20000, 32768, 45000]  # out of 65535
TONE_LABELS = ["Thin", "Soft", "Full", "Warm", "Reed"]

# ── Helpers ───────────────────────────────────────────────
def read_pot(adc):
    """Average 8 reads to reduce ADC noise."""
    return sum(adc.read_u16() for _ in range(8)) // 8

def stepped(raw, steps):
    """Map a 0–65535 ADC value to a discrete step index."""
    n   = len(steps)
    idx = (raw * n) // 65536
    return min(idx, n - 1)

def play_note(freq, duty):
    pwm.freq(max(20, min(20000, int(freq))))
    pwm.duty_u16(duty)

def stop():
    """
    Set duty to 0 AND drop freq to 1 Hz so the PWM pin sits effectively
    idle. Without the freq reset the LM386 can pick up residual switching
    noise from a high-frequency carrier and pass it to the speaker.
    """
    pwm.duty_u16(0)
    pwm.freq(10)

# ── Main loop ─────────────────────────────────────────────
print("Phase II+III running — LM386 amp, 7 keys, stepped knobs")
last_debug = ("", "", "")

while True:
    raw_pitch  = read_pot(adc_pitch)
    raw_octave = read_pot(adc_octave)
    raw_tone   = read_pot(adc_tone)

    p_idx = stepped(raw_pitch,  PITCH_RATIOS)
    o_idx = stepped(raw_octave, OCTAVE_STEPS)
    t_idx = stepped(raw_tone,   TONE_STEPS)

    pitch_ratio = PITCH_RATIOS[p_idx]
    octave_mult = OCTAVE_STEPS[o_idx]
    duty        = TONE_STEPS[t_idx]

    debug = (PITCH_LABELS[p_idx], OCTAVE_LABELS[o_idx], TONE_LABELS[t_idx])
    if debug != last_debug:
        print(f"Pitch: {debug[0]} st | Octave: {debug[1]} | Tone: {debug[2]}")
        last_debug = debug

    pressed = [i for i, btn in enumerate(buttons) if btn.value() == 0]

    if not pressed:
        stop()
    else:
        product = 1.0
        for i in pressed:
            product *= BASE_NOTES[i]
        geo_mean  = product ** (1.0 / len(pressed))
        final_freq = geo_mean * pitch_ratio * octave_mult
        play_note(final_freq, duty)

    utime.sleep_ms(10)
