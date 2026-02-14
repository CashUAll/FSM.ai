import customtkinter as ctk
from customtkinter import *
from PIL import Image
import ManipulareUnificat
import asistent
import threading

3
ctk.set_appearance_mode("system")
ctk.set_default_color_theme("dark-blue")

window = CTk()
window.title("FSM.ai")
window.resizable(False, False)

#dimensiuni fereastra
width = 800
height = 510
screen_width = window.winfo_screenwidth()
screen_height = window.winfo_screenheight()
x = int((screen_width / 2) - (width / 2))
y = int((screen_height / 2.6) - (height / 2))
window.geometry(f"{width}x{height}+{x}+{y}")

#background si logo
background = Image.open("images/imagine.png").convert("RGBA")
overlay = Image.open("images/FSM.ai.png").convert("RGBA")
overlay2 = Image.open("images/FastScreenMotion.png").convert("RGBA")

overlay = overlay.resize((350, 150))
overlay2 = overlay2.resize((180, 26))

x_img = background.width // 2 - overlay.width // 2
y_img = 128
background.paste(overlay, (x_img, y_img), overlay)
background.paste(overlay2, (440, 280), overlay2)

final_image = CTkImage(light_image=background, size=(990, 520))
label_bg = CTkLabel(window, image=final_image, text="")
label_bg.pack()
label_bg.lower()


hand_thread = None
assistant_thread = None
running_hand = False
running_assistant = False


#functii butoane
def run_hand_recognition():
    """Pornește/Oprește Hand Recognition (toate gesturile)"""
    global hand_thread, running_hand
    if not running_hand:
        running_hand = True
        ManipulareUnificat.running = True
        hand_thread = threading.Thread(target=ManipulareUnificat.porneste_HandRecognition, daemon=True)
        hand_thread.start()
        button1.configure(text="Hand Running...", fg_color="#00887B")
        print("[INFO] Hand Recognition pornit")
    else:
        running_hand = False
        ManipulareUnificat.running = False
        button1.configure(text="Hand Recognition", fg_color="#00AD9C")
        print("[INFO] Hand Recognition oprit")


def run_voice_assistant():
    """Pornește/Oprește Asistent Vocal"""
    global assistant_thread, running_assistant
    if not running_assistant:
        running_assistant = True
        asistent.running = True
        assistant_thread = threading.Thread(target=asistent.start_asistent, daemon=True)
        assistant_thread.start()
        button2.configure(text="Voice Running...", fg_color="#00887B")
        print("[INFO] Asistent Vocal pornit")
    else:
        running_assistant = False
        asistent.running = False
        button2.configure(text="Voice Assistant", fg_color="#00AD9C")
        print("[INFO] Asistent Vocal oprit")


#butoane principale
button1 = CTkButton(
    window,
    width=220,
    height=80,
    text="Hand Recognition",
    font=("Chalkboard SE", 22),
    text_color="black",
    fg_color="#00AD9C",
    hover_color="#00887B",
    corner_radius=20,
    command=run_hand_recognition
)
button1.place(relx=0.5, rely=0.70, anchor="center")

button2 = CTkButton(
    window,
    width=220,
    height=80,
    text="Voice Assistant",
    font=("Chalkboard SE", 22),
    text_color="black",
    fg_color="#00AD9C",
    hover_color="#00887B",
    corner_radius=20,
    command=run_voice_assistant
)
button2.place(relx=0.5, rely=0.88, anchor="center")


#fereastra info
def informatie_FSM():
    width1 = 800
    height1 = 500
    window_info = CTkToplevel(window)
    window_info.resizable(width=False, height=False)
    window_info.title("Ajutor")
    ctk.set_appearance_mode("system")
    window_info.transient(window)
    window_info.configure(fg_color="black")
    # pozitia ferestrei
    screen_width = window.winfo_screenwidth()
    screen_height = window.winfo_screenheight()
    x = int((screen_width / 3.8) - (width / 2))
    y = int((screen_height / 2.4) - (height / 2))
    window_info.geometry(f"{width1}x{height1}+{x}+{y}")

    tabul = CTkTabview(
        window_info,
        fg_color="black",
        segmented_button_fg_color="#00AD9C",
        segmented_button_selected_color="#016258",
        segmented_button_unselected_hover_color="#00887B"
    )
    tabul.pack(fill="both", expand=True, pady=30)

    tabul.add("Hand Recognition")
    tabul.add("Voice Assistant")
    tabul.set("Hand Recognition")

    #hand recognition
    CTkLabel(
        tabul.tab("Hand Recognition"),
        text="🖐️ TOATE GESTURILE DISPONIBILE",
        font=("Comic Sans MS", 18, "bold"),
        text_color="#00AD9C"
    ).place(relx=0.5, rely=0.03, anchor="center")

    comenzi_hand = [
        ("CONTROL MOUSE & CLICK:", ""),
        ("  • Mișcare Mouse:", "Mișcă degetul arătător în zona delimitată"),
        ("  • Click Stânga:", "Apropie degetul mare de cel mijlociu"),
        ("  • Click Dreapta:", "Apropie degetul mare de cel inelar"),
        ("  • Scroll Sus/Jos:", "Mișcă palma în sus sau jos"),
        ("", ""),
        ("CONTROL VOLUM:", ""),
        ("  • Volum Sus:", "Apropie degetul mare de cel arătător"),
        ("  • Volum Jos:", "Apropie degetul mare de cel mic"),
        ("", ""),
        ("GESTURI SPECIALE:", ""),
        ("  • Play/Pause Media:", "Ridică 3 degete simultan (ține câteva secunde)"),
        ("  • Screenshot:", "Shaka - ridică degetul mare + mic (ține câteva secunde)"),
        ("  • Pauză Temporară:", "Închide pumnul - oprește toate gesturile"),
        ("", ""),
        ("OPRIRE:", "Apasă 'q' în fereastra video sau butonul din interfață"),
    ]

    y = 0.12
    for cmd, desc in comenzi_hand:
        if cmd and not desc:
            CTkLabel(tabul.tab("Hand Recognition"), text=cmd,
                     font=("Comic Sans MS", 14, "bold"),
                     text_color="#FFD700").place(relx=0.05, rely=y)
            y += 0.05
        elif cmd:
            CTkLabel(tabul.tab("Hand Recognition"), text=cmd,
                     font=("Comic Sans MS", 13, "bold"),
                     text_color="#00AD9C").place(relx=0.05, rely=y)
            if desc:
                CTkLabel(tabul.tab("Hand Recognition"), text=desc,
                         font=("Comic Sans MS", 12),
                         text_color="white").place(relx=0.35, rely=y)
            y += 0.05
        else:
            y += 0.02

    # ---------- VOICE ASSISTANT ----------
    CTkLabel(
        tabul.tab("Voice Assistant"),
        text="🎤 COMENZI VOCALE DISPONIBILE",
        font=("Comic Sans MS", 18, "bold"),
        text_color="#00AD9C"
    ).place(relx=0.5, rely=0.05, anchor="center")

    comenzi_vocal = [
        ("SITE-URI WEB:", ""),
        ("  • YouTube:", "Deschide YouTube"),
        ("  • Google:", "Deschide Google Search"),
        ("  • Facebook:", "Deschide Facebook"),
        ("  • Gmail:", "Deschide Gmail"),
        ("  • WhatsApp:", "Deschide WhatsApp Web"),
        ("", ""),
        ("APLICAȚII:", ""),
        ("  • Calculator:", "Deschide Calculatorul"),
        ("  • Notepad:", "Deschide Notepad"),
        ("  • Fișiere:", "Deschide File Explorer"),
        ("  • Setări:", "Deschide Settings"),
        ("  • CMD:", "Deschide Command Prompt"),
        ("", ""),
        ("CONTROL:", ""),
        ("  • Stop:", "Oprește asistentul vocal"),
    ]

    y = 0.07
    for cmd, desc in comenzi_vocal:
        if cmd and not desc:
            CTkLabel(tabul.tab("Voice Assistant"), text=cmd,
                     font=("Comic Sans MS", 14, "bold"),
                     text_color="#FFD700").place(relx=0.05, rely=y)
            y += 0.09
        elif cmd:
            CTkLabel(tabul.tab("Voice Assistant"), text=cmd,
                     font=("Comic Sans MS", 13, "bold"),
                     text_color="#00AD9C").place(relx=0.05, rely=y)
            if desc:
                CTkLabel(tabul.tab("Voice Assistant"), text=desc,
                         font=("Comic Sans MS", 12),
                         text_color="white").place(relx=0.30, rely=y)
            y += 0.049
        else:
            y += 0.02

    CTkLabel(tabul.tab("Voice Assistant"),
             text="📢 Spune: 'Deschide [nume aplicație/site]' pentru comenzi",
             font=("Comic Sans MS", 11, "italic"),
             text_color="#FFD700").place(relx=0.5, rely=0.98, anchor="center")

    #titlu
    CTkLabel(window_info, text="Informație FSM.ai",
             font=("Chalkboard SE", 24),
             text_color="#00AD9C").place(relx=0.5, rely=0.04, anchor="center")

    #butoane iesire
    icon_exit = CTkImage(light_image=Image.open("images/iesi.png"))
    CTkButton(
        window_info,
        image=icon_exit,
        text="",
        width=40,
        height=40,
        fg_color="#016258",
        hover_color="#00887B",
        corner_radius=20,
        command=window_info.destroy
    ).place(relx=0.95, rely=0.08, anchor="center")


#buton info
icon_info = CTkImage(light_image=Image.open("images/setup.png"))
CTkButton(
    window,
    image=icon_info,
    text="",
    width=40,
    height=40,
    fg_color="#016258",
    hover_color="#00887B",
    corner_radius=20,
    command=informatie_FSM
).place(relx=0.95, rely=0.08, anchor="center")


# cleanup la inchidere
def on_closing():
    global running_hand, running_assistant
    print("[INFO] Închidere aplicație...")

    running_hand = False
    running_assistant = False
    ManipulareUnificat.running = False
    asistent.running = False

    import time
    time.sleep(0.5)

    window.destroy()


window.protocol("WM_DELETE_WINDOW", on_closing)

print("=" * 50)
print("=== FSM.ai PORNIT CU SUCCES ===")
print("=" * 50)
print("[INFO] 2 Butoane disponibile:")
print("  1️⃣  Hand Recognition - Toate gesturile unite")
print("  2️⃣  Voice Assistant - Comenzi vocale")
print("=" * 50)
window.mainloop()