from machine import Pin, ADC, I2C, PWM
from time import sleep_ms, ticks_ms, ticks_diff
from math import sin, pi, sqrt, log
import framebuf
from monitor import ConditionMonitor


class OLED(framebuf.FrameBuffer):
    def __init__(self, bus, address=0x3c):
        self.bus = bus
        self.address = address
        self.buffer = bytearray(1024)
        super().__init__(self.buffer, 128, 64, framebuf.MONO_VLSB)
        for value in (0xAE, 0x20, 0x00, 0x40, 0xA1, 0xA8, 0x3F,
                      0xC8, 0xD3, 0x00, 0xDA, 0x12, 0xD5, 0x80,
                      0xD9, 0xF1, 0xDB, 0x30, 0x81, 0xCF, 0xA4,
                      0xA6, 0x8D, 0x14, 0xAF):
            self.command(value)
        self.fill(0)
        self.show()

    def command(self, value):
        self.bus.writeto(self.address, bytes((0, value)))

    def show(self):
        for value in (0x21, 0, 127, 0x22, 0, 7):
            self.command(value)
        self.bus.writeto(self.address, b"\x40" + self.buffer)


pot = ADC(26)
ntc = ADC(27)
green = Pin(16, Pin.OUT)
yellow = Pin(17, Pin.OUT)
red = Pin(18, Pin.OUT)
button = Pin(15, Pin.IN, Pin.PULL_UP)
buzzer = PWM(Pin(14))
buzzer.freq(1000)
buzzer.duty_u16(0)
oled = OLED(I2C(0, sda=Pin(0), scl=Pin(1), freq=400000))


def read_temperature():
    try:
        raw = ntc.read_u16()
        if raw <= 100 or raw >= 65435:
            return None
        ratio = raw / (65535 - raw)
        temp = 1 / (log(ratio) / 3950 + 1 / 298.15) - 273.15
        return temp if -40 <= temp <= 125 else None
    except (OSError, ValueError, ZeroDivisionError):
        return None


monitor = ConditionMonitor()


def show_status(status):
    green.value(int(status == "NORMAL"))
    yellow.value(int(status == "WARNING"))
    red.value(int(status in ("ALERT", "FAULT")))


def draw_screen(rms, temp, status, page):
    oled.fill(0)
    oled.text("PULSEGUARD", 0, 0, 1)
    oled.hline(0, 10, 128, 1)
    if page == 0:
        oled.text("RMS: {:.3f} g".format(rms), 0, 15, 1)
        label = "Temp: ERR" if temp is None else "Temp: {:.1f} C".format(temp)
        oled.text(label, 0, 29, 1)
        oled.text("Status: " + status, 0, 46, 1)
    else:
        oled.text("LIMITS", 0, 15, 1)
        oled.text("RMS W .06 A .12", 0, 27, 1)
        oled.text("Temp W45 A60 C", 0, 39, 1)
        oled.text("W=warn A=alert", 0, 52, 1)
    oled.show()


page = 0
raw_button = button.value()
stable_button = raw_button
changed_at = ticks_ms()
last_status = None
last_rms = 0.0
last_temp = None
alarm_started = ticks_ms()


def poll_controls():
    global page, raw_button, stable_button, changed_at
    now = ticks_ms()
    reading = button.value()
    if reading != raw_button:
        raw_button = reading
        changed_at = now
    if reading != stable_button and ticks_diff(now, changed_at) >= 30:
        stable_button = reading
        if stable_button == 0:
            page = 1 - page
            if last_status is not None:
                draw_screen(last_rms, last_temp, last_status, page)
    elapsed = ticks_diff(now, alarm_started)
    audible = last_status in ("ALERT", "FAULT") and elapsed % 1000 < 200
    buzzer.duty_u16(32768 if audible else 0)


print("window,knob,rms_g,temp_c,status")
window = 0
while True:
    knob = pot.read_u16() / 65535
    peak = 0.20 * knob * sqrt(2)
    squares = 0.0
    for i in range(100):
        sample = peak * sin(2 * pi * 10 * i / 100)
        squares += sample * sample
        poll_controls()
        sleep_ms(10)
    rms = sqrt(squares / 100)
    temp = read_temperature()
    status = monitor.update(rms, temp)
    if status != last_status:
        alarm_started = ticks_ms()
    last_status, last_rms, last_temp = status, rms, temp
    show_status(status)
    draw_screen(rms, temp, status, page)
    poll_controls()
    window += 1
    temp_text = "ERR" if temp is None else "{:.1f}".format(temp)
    print("{},{:.2f},{:.4f},{},{}".format(window, knob, rms, temp_text, status))

