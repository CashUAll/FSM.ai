
import speech_recognition as sr
import webbrowser
import os
import subprocess

# Variabilă globală pentru controlul buclei
running = False


def executa_comanda(text):
    """Execută comanda vocală primită"""
    text = text.lower()

    # LISTA DE SITE-URI
    site_uri = {
        "google": "https://www.google.com",
        "youtube": "https://www.youtube.com",
        "facebook": "https://www.facebook.com",
        "gmail": "https://mail.google.com",
        "whatsapp": "https://web.whatsapp.com",
        "wikipedia": "https://www.wikipedia.org",
        "emag": "https://www.emag.ro",
        "reddit": "https://www.reddit.com",
        "netflix": "https://www.netflix.com",
        "chatgpt": "https://chat.openai.com"
    }

    # LISTA DE APLICAȚII
    aplicatii = {
        "calculator": "calc.exe",
        "notepad": "notepad.exe",
        "fișiere": "explorer.exe",
        "setări": "start ms-settings:",
        "cmd": "cmd.exe"
    }

    # Verificare comandă "stop"
    if "stop" in text or "oprește" in text:
        print("[INFO] Comanda STOP - oprire asistent vocal")
        global running
        running = False
        return

    # Verificare comandă "deschide"
    if "deschide" in text:
        gasit = False

        # Verificăm site-uri
        for nume, link in site_uri.items():
            if nume in text:
                print(f"[INFO] Deschid site-ul: {nume}")
                webbrowser.open(link)
                gasit = True
                break

        # Verificăm aplicații
        if not gasit:
            for nume, cale in aplicatii.items():
                if nume in text:
                    print(f"[INFO] Deschid aplicația: {nume}")
                    try:
                        if "start" in cale:
                            os.system(cale)
                        else:
                            subprocess.Popen(cale)
                        gasit = True
                    except Exception as e:
                        print(f"[EROARE] Nu s-a putut deschide {nume}: {e}")
                    break

        if not gasit:
            print("[WARNING] Nu am găsit acest site sau aplicație")


def asculta():
    """Ascultă și recunoaște comanda vocală"""
    r = sr.Recognizer()

    try:
        with sr.Microphone() as source:
            print("\n[ASCULT] Spune 'Deschide [nume]' sau 'Stop'...")
            r.adjust_for_ambient_noise(source, duration=0.5)
            audio = r.listen(source, timeout=5, phrase_time_limit=5)

        try:
            comanda = r.recognize_google(audio, language='ro-RO')
            print(f"[RECUNOSCUT] {comanda}")
            executa_comanda(comanda)
        except sr.UnknownValueError:
            pass
        except sr.RequestError as e:
            print(f"[EROARE] Google Speech: {e}")
    except sr.WaitTimeoutError:
        pass
    except Exception as e:
        print(f"[EROARE] Microfon: {e}")


def start_asistent():
    """Funcția principală pentru pornirea asistentului vocal"""
    global running

    print("\n" + "=" * 60)
    print("=== ASISTENT VOCAL PORNIT ===")
    print("=" * 60)
    print("Comenzi disponibile:")
    print("  • 'Deschide [Google/YouTube/Facebook/Gmail/WhatsApp/etc.]'")
    print("  • 'Deschide [Calculator/Notepad/Fișiere/Setări/CMD]'")
    print("  • 'Stop' pentru oprire")
    print("=" * 60 + "\n")

    while running:
        try:
            asculta()
        except KeyboardInterrupt:
            print("\n[INFO] Asistent oprit de utilizator")
            break
        except Exception as e:
            print(f"[EROARE] {e}")

    print("[INFO] Asistent Vocal oprit")
    running = False


if __name__ == "__main__":
    running = True
    start_asistent()