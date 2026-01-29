
import serial
import pyautogui
import time

PORT = 'COM3'
pyautogui.FAILSAFE = True

# ========== INSTELLINGEN ==========
GEVOELIGHEID = 40
DEADZONE = 80
# ==================================

try:
    arduino = serial.Serial(port=PORT, baudrate=9600, timeout=0.01)
    print(f"✅ Verbonden met {PORT}")
    time.sleep(2)
    arduino.reset_input_buffer()

    print(f"🖱️  Muisbesturing actief!")
    print(f"Gevoeligheid: {GEVOELIGHEID} | Deadzone: {DEADZONE}\n")

    # Variabele om knopdrukkingen bij te houden
    button_was_pressed = False  # ← Nieuw!

    while True:
        if arduino.in_waiting > 0:
            line = arduino.readline().decode('utf-8').strip()

            if line:
                data = line.split(',')

                if len(data) == 3:
                    try:
                        x_raw = int(data[0])
                        y_raw = int(data[1])
                        button = int(data[2])

                        # Bereken beweging
                        move_x = 0
                        move_y = 0

                        if abs(x_raw - 512) > DEADZONE:
                            move_x = (x_raw - 512) // GEVOELIGHEID

                        if abs(y_raw - 512) > DEADZONE:
                            move_y = -(y_raw - 512) // GEVOELIGHEID

                        if move_x != 0 or move_y != 0:
                            pyautogui.moveRel(move_x, move_y, _pause=False)

                        # ========== DEBOUNCE LOGICA ==========
                        if button == 0 and not button_was_pressed:
                            # Knop net ingedrukt (overgang van 1 → 0)
                            pyautogui.click()
                            print("🖱️  KLIK!")
                            button_was_pressed = True
                        elif button == 1:
                            # Knop losgelaten (overgang van 0 → 1)
                            button_was_pressed = False
                        # =====================================

                    except ValueError:
                        pass

except KeyboardInterrupt:
    print("\n👋 Gestopt")
except Exception as e:
    print(f"❌ Fout: {e}")
finally:
    if 'arduino' in locals():
        arduino.close()