# PulseGuard

PulseGuard is a machine condition monitor I built in Wokwi using a Raspberry Pi Pico and MicroPython. A potentiometer stands in for vibration intensity, while an NTC sensor supplies temperature readings. The Pico calculates a vibration RMS value and shows the current condition on an OLED, LEDs and a buzzer.

I used simulated inputs so I could work on the firmware and test state transitions without physical hardware.

## Circuit and display

![PulseGuard circuit in Wokwi](media/circuit-overview.png)

The screenshots below show the live readings and the limits page.

| Live readings | Limits page |
| --- | --- |
| ![Normal condition](media/normal-display.png) | ![Threshold display](media/limits-display.png) |

## System architecture

```mermaid
flowchart LR
  P[Potentiometer] --> S[Synthetic waveform and RMS]
  N[NTC sensor] --> T[Temperature conversion]
  S --> M[Condition monitor]
  T --> M
  M --> O[OLED]
  M --> L[Status LEDs]
  M --> B[Alert buzzer]
  M --> C[Serial CSV]
  K[Button] --> D[Debounce and page selection]
  D --> O
```

## Inputs and outputs

| Input | Processing | Output |
| --- | --- | --- |
| Potentiometer on GP26 | Synthetic waveform and RMS | Vibration level |
| NTC on GP27 | Beta-model conversion | Temperature in Celsius |
| Button on GP15 | Debounce and page selection | OLED page |
| RMS and temperature | Hysteresis and fault recovery | LEDs, buzzer, OLED and CSV |

## Circuit

Open [diagram.json](diagram.json) in Wokwi for the editable circuit. The [connection diagram](docs/connections.svg) summarizes the signal and power connections.

| Component | Pico connection |
| --- | --- |
| Potentiometer | SIG GP26, VCC 3V3, GND GND |
| NTC module | OUT GP27, VCC 3V3, GND GND |
| SSD1306 OLED | SDA GP0, SCL GP1, VCC 3V3, GND GND |
| Green, yellow, red LEDs | GP16, GP17, GP18 respectively, each through 330 Ω to LED anode; cathodes to GND |
| Button | GP15 to GND, internal pull-up |
| Piezo buzzer | Positive GP14, negative GND |

## Condition logic

| Input | Warning enters | Warning clears below | Alert enters | Alert clears below |
| --- | --- | --- | --- | --- |
| RMS (g) | 0.06 | 0.05 | 0.12 | 0.10 |
| Temperature (°C) | 45 | 42 | 60 | 57 |

The more severe channel determines the status. Invalid readings trigger FAULT, and three consecutive valid windows are required for recovery. ALERT and FAULT pulse the buzzer. The button switches between readings and threshold information.

## Run in VS Code

1. Install the Wokwi extension and use the [official MicroPython template](https://github.com/wokwi/wokwi-vscode-micropython).
2. Copy main.py and monitor.py into the template root. Copy diagram.json into the template's pi-pico folder, replacing its diagram.json. Keep the supplied firmware and wokwi.toml.
3. Start Wokwi: Start Simulator, select pi-pico and keep the simulator tab visible.
4. From the template root run

```powershell
python -m mpremote connect port:rfc2217://localhost:4000 fs cp monitor.py :monitor.py + run main.py
```

Use the port in pi-pico/wokwi.toml if it differs. Install mpremote matching the template firmware as described in the template guide.

## Run tests

From this repository's root run

```powershell
python -m unittest discover -s tests -v
```

The tests exercise threshold boundaries, channel history, invalid inputs and recovery. See [test evidence](evidence/test-results.txt).

## Demonstration checklist

- Set low vibration and 24°C for NORMAL.
- Raise the NTC to 50°C for WARNING, then 65°C for ALERT.
- Lower it to 58°C and observe the alert remain active until below 57°C.
- Press the button to change the OLED page.
- Observe the pulsed buzzer during ALERT.

## Limitations

Vibration is generated synthetically. Sampling uses approximate sleep intervals. Thresholds are illustrative and do not establish machine safety. Floating ADC inputs can appear valid. Physical sensor accuracy, timing and electrical behavior need hardware validation.

## Project layout

```text
main.py              Pico firmware and peripherals
monitor.py           Condition logic
diagram.json         Wokwi circuit
docs/connections.svg  Connection diagram
tests/test_monitor.py
evidence/test-results.txt
```

