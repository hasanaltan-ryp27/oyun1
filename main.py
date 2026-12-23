"""KAYIP SİNYAL: KARANLIK PROTOKOL - 3 sahneli oyun (yalnızca standart kütüphane)."""
import math
import os
import random
import threading
import tkinter as tk

try:
    import winsound  # yalnızca Windows'ta vardır
except ImportError:
    winsound = None

W, H = 800, 600
RENKLER = ["#e74c3c", "#2ecc71", "#3498db", "#f1c40f"]
PEDLER = [(230, 130), (410, 130), (230, 310), (410, 310)]

pencere = tk.Tk()
pencere.title("Kayıp Sinyal: Karanlık Protokol")
pencere.resizable(False, False)
c = tk.Canvas(pencere, width=W, height=H, bg="#0b0e1a", highlightthickness=0)
c.pack()

basili = set()
yildizlar = [[random.randrange(W), random.randrange(H), random.choice((1, 2, 3))] for _ in range(70)]
oyun = {"sahne": "menu", "can": 3, "puan": 0, "rekor": 0, "t": 0, "sarsinti": 0}
parcaciklar = []
KASALAR = [(180, 180, 250, 330), (340, 380, 480, 430), (580, 150, 650, 320)]
HIKAYE = {
    "istasyon": "KAYIT 01\nElektrik kesildi, güvenlik robotları delirdi.\n3 enerji pili bul ve kapıya ulaş.\nSHIFT ile koşabilirsin.",
    "reaktor": "KAYIT 02\nReaktör kilitli. Eski teknisyenin notu:\n'Işıkları izle, aynı sırayla bas.'",
    "kacis": "KAYIT 04\nSinyal yolda ama istasyon çöküyor!\nMeteorlardan kaç, veri kristallerini topla.",
    "savas": "KAYIT 03\nHer şeyin arkasındaki ANA DRON uyandı.\nLazer uyarısına dikkat et, yeşil kalpleri topla.\nSPACE ile ateş et.",
}


def patlat(x, y, renk, adet=20):
    for _ in range(adet):
        parcaciklar.append([x, y, random.uniform(-5, 5), random.uniform(-5, 5), 30, renk])


def basla(sahne):
    """Sahneye geçer ve sahnenin başlangıç değerlerini kurar."""
    oyun.update(sahne=sahne, x=60, y=530, koruma=60)
    parcaciklar.clear()
    ses("gecis")
    oyun.update(hikaye=HIKAYE[sahne], harf=0, enerji=100, lazer=None, kalp=None)
    if sahne == "istasyon":
        oyun["piller"] = [[720, 80], [90, 90], [700, 500]]
        # robot: x, y, hız x, hız y
        oyun["robotlar"] = [[300, 100, 3, 0], [100, 300, 4, 0], [550, 200, 0, 3], [400, 450, -3, 2]]
    elif sahne == "reaktor":
        oyun.update(tur=1)
        yeni_dizi()
    elif sahne == "kacis":
        kacis_kur()
    elif sahne == "savas":
        oyun.update(x=400, y=540, boss=[400, 110, 4], boss_can=30, mermiler=[], bombalar=[], bekle=0)


def yeni_dizi():
    oyun["dizi"] = [random.randrange(4) for _ in range(oyun["tur"] + 2)]
    oyun.update(girilen=0, gosterim=0, yanan=None, parlama=0)


def hasar():
    if oyun["koruma"] > 0:
        return
    oyun["can"] -= 1
    oyun["hasar_sayisi"] += 1
    ses("hasar")
    oyun.update(koruma=90, sarsinti=15)
    patlat(oyun.get("x", 400), oyun.get("y", 300), "#ff5555")
    if oyun["can"] <= 0:
        bitir("kaybetti")


def bitir(sonuc):
    if sonuc == "kazandi":
        oyun["puan"] += oyun["can"] * 500 + max(0, 3000 - oyun["t"] // 3)
    oyun["rekor"] = max(oyun["rekor"], oyun["puan"])
    rekor_yaz(oyun["rekor"])
    oyun["basarimlar"] = basarimlari_hesapla(sonuc)
    oyun["sahne"] = sonuc
    if sonuc == "kazandi":
        ses("zafer")


def pede_bas(i):
    if oyun.get("hikaye") or oyun["sahne"] != "reaktor" or oyun["gosterim"] >= 0:
        return  # dizi gösterilirken giriş alınmaz
    oyun.update(yanan=i, parlama=12)
    ses(f"ped{i}")
    if i != oyun["dizi"][oyun["girilen"]]:
        oyun["koruma"] = 0
        oyun["hata"] += 1
        hasar()
        oyun.update(girilen=0, gosterim=0)
        return
    oyun["girilen"] += 1
    oyun["puan"] += 50
    if oyun["girilen"] == len(oyun["dizi"]):
        patlat(400, 300, "#2ecc71", 60)
        if oyun["tur"] == 3:
            basla("savas")
        else:
            oyun["tur"] += 1
            yeni_dizi()


def tus(olay):
    k = olay.keysym.lower()
    basili.add(k)
    if k == "return" and oyun.get("hikaye"):
        oyun["hikaye"] = None
        return
    if k == "return" and oyun["sahne"] in ("menu", "kazandi", "kaybetti"):
        yeni_oyun()
    elif k == "escape" and (oyun["duraklat"] or oyun["sahne"] in ("kazandi", "kaybetti")):
        oyun.update(sahne="menu", duraklat=False, hikaye=None)
    elif oyun["sahne"] == "menu":
        menu_tusu(k)
    elif k == "p" and oyun["sahne"] not in ("kazandi", "kaybetti"):
        oyun["duraklat"] = not oyun["duraklat"]
    elif oyun["duraklat"]:
        return
    elif k in ("1", "2", "3", "4"):
        pede_bas(int(k) - 1)


def tikla(olay):
    if oyun["duraklat"]:
        return
    for i, (x, y) in enumerate(PEDLER):
        if x <= olay.x <= x + 160 and y <= olay.y <= y + 160:
            pede_bas(i)


def yuru(hiz):
    dx = bool(basili & {"right", "d"}) - bool(basili & {"left", "a"})
    dy = bool(basili & {"down", "s"}) - bool(basili & {"up", "w"})
    if basili & {"shift_l", "shift_r"} and oyun["enerji"] > 0 and (dx or dy):
        hiz *= 1.8
        oyun["enerji"] -= 2
        parcaciklar.append([oyun["x"], oyun["y"], 0, 0, 10, "#0077aa"])
    else:
        oyun["enerji"] = min(100, oyun["enerji"] + 0.5)
    engeller = KASALAR if oyun["sahne"] == "istasyon" else []
    for eksen, fark, sinir in (("x", dx * hiz, W), ("y", dy * hiz, H)):
        eski = oyun[eksen]
        oyun[eksen] = min(max(eski + fark, 16), sinir - 16)
        if any(a - 14 < oyun["x"] < p + 14 and b - 14 < oyun["y"] < q + 14 for a, b, p, q in engeller):
            oyun[eksen] = eski


def guncelle():
    if oyun["duraklat"]:
        return
    for y in yildizlar:
        y[1] = (y[1] + y[2] * 0.4) % H
    for p in parcaciklar:
        p[0] += p[2]
        p[1] += p[3]
        p[4] -= 1
    parcaciklar[:] = [p for p in parcaciklar if p[4] > 0]
    oyun["sarsinti"] = max(0, oyun["sarsinti"] - 1)
    sahne = oyun["sahne"]
    if sahne in ("menu", "kazandi", "kaybetti"):
        return
    if oyun["hikaye"]:
        oyun["harf"] += 1
        return
    oyun["t"] += 1
    oyun["koruma"] -= 1

    if sahne == "istasyon":
        yuru(4)
        ben = (oyun["x"], oyun["y"])
        for r in oyun["robotlar"]:
            r[0] += r[2] * ayar()["hiz"]
            r[1] += r[3] * ayar()["hiz"]
            if not 20 < r[0] < W - 20:
                r[2] *= -1
            if not 60 < r[1] < H - 20:
                r[3] *= -1
            if math.dist(ben, r[:2]) < 32:
                hasar()
        for pil in oyun["piller"][:]:
            if math.dist(ben, pil) < 30:
                oyun["piller"].remove(pil)
                oyun["puan"] += 200
                patlat(*pil, "#f1c40f")
                ses("topla")
        if not oyun["piller"] and math.dist(ben, (400, 70)) < 45:
            basla("reaktor")

    elif sahne == "reaktor" and oyun["gosterim"] >= 0:
        adim, an = divmod(oyun["gosterim"], 36)
        if adim > len(oyun["dizi"]):
            oyun.update(gosterim=-1, yanan=None)
        else:
            # ilk adım hazırlık beklemesidir
            oyun["yanan"] = oyun["dizi"][adim - 1] if adim and an < 24 else None
            oyun["gosterim"] += 1
    elif sahne == "reaktor":
        oyun["parlama"] -= 1
        if oyun["parlama"] <= 0:
            oyun["yanan"] = None

    elif sahne == "savas":
        yuru(6)
        boss = oyun["boss"]
        ofke = oyun["boss_can"] <= 15  # canı yarıya inince hızlanır
        boss[0] += boss[2] * (1.6 if ofke else 1)
        if boss[0] < 70:
            boss[2] = abs(boss[2])
        if boss[0] > W - 70:
            boss[2] = -abs(boss[2])
        oyun["bekle"] -= 1
        if "space" in basili and oyun["bekle"] <= 0:
            oyun["mermiler"].append([oyun["x"], oyun["y"] - 20])
            oyun["bekle"] = 12
        if oyun["t"] % (22 if ofke else 36) == 0:
            for vx in ((-2, 0, 2) if ofke else (0,)):
                aci = (oyun["x"] - boss[0]) / 90
                oyun["bombalar"].append([boss[0], boss[1] + 30, vx + aci, 5])
        if oyun["boss_can"] <= 20:
            if oyun["lazer"] is None and oyun["t"] % 200 == 0:
                oyun["lazer"] = [oyun["x"], 0]
            if oyun["lazer"]:
                oyun["lazer"][1] += 1
                if oyun["lazer"][1] > 60 and abs(oyun["x"] - oyun["lazer"][0]) < 32:
                    hasar()
                if oyun["lazer"][1] > 90:
                    oyun["lazer"] = None
        if oyun["kalp"] is None and oyun["t"] % 420 == 0:
            oyun["kalp"] = [random.randint(40, W - 40), 150]
        if oyun["kalp"]:
            oyun["kalp"][1] += 2
            if math.dist(oyun["kalp"], (oyun["x"], oyun["y"])) < 30:
                oyun["can"] = min(ayar()["can"], oyun["can"] + 1)
                patlat(*oyun["kalp"], "#2ecc71")
                oyun["kalp"] = None
            elif oyun["kalp"][1] > H:
                oyun["kalp"] = None
        for m in oyun["mermiler"][:]:
            m[1] -= 10
            if abs(m[0] - boss[0]) < 60 and abs(m[1] - boss[1]) < 30:
                oyun["mermiler"].remove(m)
                oyun["boss_can"] -= 1
                oyun["puan"] += 100
                patlat(m[0], m[1], "#ff9f43", 8)
            elif m[1] < 0:
                oyun["mermiler"].remove(m)
        for b in oyun["bombalar"][:]:
            b[0] += b[2]
            b[1] += b[3] * ayar()["hiz"]
            if math.dist((b[0], b[1]), (oyun["x"], oyun["y"])) < 22:
                oyun["bombalar"].remove(b)
                hasar()
            elif b[1] > H:
                oyun["bombalar"].remove(b)
        if oyun["boss_can"] <= 0 and oyun["sahne"] == "savas":
            patlat(boss[0], boss[1], "#f1c40f", 150)
            basla("kacis")

    elif sahne == "kacis":
        kacis_guncelle()


def daire(x, y, r, renk, **ek):
    c.create_oval(x - r, y - r, x + r, y + r, fill=renk, outline="", **ek)


def yaz(metin, y, renk="white", boyut=14, x=400):
    c.create_text(x, y, text=metin, fill=renk, font=("Consolas", boyut, "bold"), justify="center")


def oyuncu():
    if oyun["koruma"] > 0 and oyun["koruma"] % 10 < 5:
        return  # hasar sonrası yanıp söner
    x, y = oyun["x"], oyun["y"]
    adim = math.sin(oyun["t"] / 3) * 4 if basili else 0
    c.create_line(x - 6, y + 10, x - 7, y + 20 + adim, fill="#ccd", width=6)
    c.create_line(x + 6, y + 10, x + 7, y + 20 - adim, fill="#ccd", width=6)
    c.create_rectangle(x - 15, y - 4, x - 9, y + 10, fill="#e67e22", outline="")
    c.create_oval(x - 10, y - 4, x + 10, y + 16, fill="#e8ecf5", outline="")
    daire(x, y - 9, 11, "#e8ecf5")
    c.create_oval(x - 8, y - 14, x + 8, y - 5, fill="#00d2ff", outline="#036")


def ciz():
    c.delete("all")
    for x, y, b in yildizlar:
        c.create_rectangle(x, y, x + b, y + b, fill="#8890b0", outline="")
    s, t = oyun["sahne"], oyun["t"]
    if s == "menu":
        daire(680, 520, 150, "#1f3a68")
        daire(650, 490, 40, "#2b4f86")
        c.create_oval(480, 470, 880, 570, outline="#7f8fc0", width=3)
        ux, uy = 400 + 330 * math.cos(oyun["rekor"] + random.random() / 50), 90
        daire(ux, uy, 6, "#e74c3c")
        yaz("KAYIP SİNYAL", 160, "#00d2ff", 48)
        yaz("KARANLIK PROTOKOL", 220, "#e74c3c", 22)
        yaz("İstasyon sustu. Robotlar kontrolden çıktı.\nSinyali göndermek sana kaldı.", 310)
        yaz("WASD/oklar: hareket   SPACE: ateş   1-4 / fare: reaktör", 400, "#aab")
        yaz("ENTER ile başla", 485, "#2ecc71", 22)
        menu_eki()
    elif s == "istasyon":
        acik = not oyun["piller"]
        for gx in range(0, W, 50):
            c.create_line(gx, 0, gx, H, fill="#1c2338")
        for gy in range(0, H, 50):
            c.create_line(0, gy, W, gy, fill="#1c2338")
        for a, b, p, q in KASALAR:
            c.create_rectangle(a, b, p, q, fill="#5b4a32", outline="#a98d5f", width=3)
            c.create_line(a, b, p, q, fill="#a98d5f", width=3)
        daire(400, 70, 30, "#2ecc71" if acik else "#553333")
        for x, y in oyun["piller"]:
            daire(x, y, 10 + math.sin(t / 8) * 3, "#f1c40f")
        oyuncu()
        # el feneri: çok kalın siyah çerçeveli halka, ortası görünür
        r, k = 130 + random.randint(-2, 2), 1100
        x, y = oyun["x"], oyun["y"]
        c.create_oval(x - r - k / 2, y - r - k / 2, x + r + k / 2, y + r + k / 2, outline="black", width=k)
        for rx, ry, *_ in oyun["robotlar"]:  # gözler karanlıkta parlar
            daire(rx - 6, ry, 3, "red")
            daire(rx + 6, ry, 3, "red")
            if math.dist((x, y), (rx, ry)) < r:
                c.create_line(rx, ry - 14, rx, ry - 25, fill="#aaa", width=2)
                daire(rx, ry - 25, 3, "red")
                c.create_rectangle(rx - 16, ry - 14, rx + 16, ry + 14, fill="#667", outline="#dde", width=2)
                for yon in (-1, 1):
                    daire(rx + yon * 6, ry - 2, 4, "red")
                    daire(rx + yon * 11, ry + 17, 5, "#333")
                c.create_line(rx - 8, ry + 8, rx + 8, ry + 8, fill="black", width=2)
        for px, py in oyun["piller"]:
            daire(px, py, 3, "#f1c40f")  # pillerin zayıf ışığı
        yaz("SAHNE 1: " + ("Kapı açıldı! Yukarı ortaya git." if acik else f"Enerji pili topla ({3 - len(oyun['piller'])}/3)"), 20)
    elif s == "reaktor":
        for i, (x, y) in enumerate(PEDLER):
            yanik = oyun["yanan"] == i
            c.create_rectangle(x, y, x + 160, y + 160, fill=RENKLER[i] if yanik else "#222a40",
                               outline=RENKLER[i], width=6)
            yaz(str(i + 1), y + 80, "white", 28, x + 80)
        yaz(f"SAHNE 2: Reaktörü yeniden başlat - Tur {oyun['tur']}/3", 40)
        yaz("İzle..." if oyun["gosterim"] >= 0 else "Sıra sende!", 90, "#f1c40f", 20)
    elif s == "savas":
        bx, by, _ = oyun["boss"]
        c.create_polygon(bx - 70, by, bx - 30, by - 30, bx + 30, by - 30, bx + 70, by, bx, by + 35,
                         fill="#8e44ad", outline="#e74c3c", width=3)
        daire(bx, by - 2, 12, "#ff3333" if t % 30 < 15 else "#ffaaaa")
        c.create_rectangle(200, 40, 200 + 400 * oyun["boss_can"] / 30, 52, fill="#e74c3c", outline="")
        for x, y in oyun["mermiler"]:
            c.create_line(x, y, x, y - 14, fill="#00ffcc", width=4)
        for x, y, *_ in oyun["bombalar"]:
            daire(x, y, 8, "#ff9f43")
        if oyun["lazer"]:
            lx, an = oyun["lazer"]
            if an > 60:
                c.create_line(lx, by + 30, lx, H, fill="#ff2255", width=44)
                c.create_line(lx, by + 30, lx, H, fill="white", width=14)
            else:
                c.create_line(lx, by + 30, lx, H, fill="#ff2255", width=2, dash=(8, 6))
        if oyun["kalp"]:
            yaz("♥", oyun["kalp"][1], "#2ecc71", 30, oyun["kalp"][0])
        oyuncu()
        yaz("SAHNE 3: Ana Dron'u yok et! (SPACE)", 20)
    elif s == "kacis":
        kacis_ciz()
    else:
        kazandi = s == "kazandi"
        yaz("SİNYAL GÖNDERİLDİ!" if kazandi else "BAĞLANTI KOPTU", 220,
            "#2ecc71" if kazandi else "#e74c3c", 40)
        yaz(f"Puan: {oyun['puan']}    Rekor: {oyun['rekor']}", 310, "#f1c40f", 22)
        sonuc_eki()
        if kazandi and random.random() < 0.08:
            patlat(random.randrange(W), random.randrange(100, 400), random.choice(RENKLER), 30)
    if s in ("istasyon", "savas", "kacis"):
        c.create_rectangle(20, 555, 20 + oyun["enerji"], 563, fill="#00d2ff", outline="")
    for x, y, *_, renk in parcaciklar:
        daire(x, y, 3, renk)
    if s in ("istasyon", "reaktor", "savas", "kacis"):
        yaz("♥ " * oyun["can"], 580, "#ff5566", 20, 70)
        yaz(f"Puan: {oyun['puan']}", 580, x=710)
    if s in ("istasyon", "reaktor", "savas", "kacis") and oyun["hikaye"]:
        c.create_rectangle(100, 180, 700, 420, fill="#05070f", outline="#00d2ff", width=3)
        yaz(oyun["hikaye"][:oyun["harf"]], 285, "#aef", 14)
        yaz("ENTER ile devam", 390, "#2ecc71", 12)
    if oyun["duraklat"]:
        duraklat_ekrani()
    if oyun["sarsinti"]:
        c.move("all", random.randint(-6, 6), random.randint(-6, 6))


# ---------------------------------------------------------------------------
# ZORLUK, SES, REKOR VE BAŞARIMLAR
# ---------------------------------------------------------------------------
ZORLUKLAR = {
    "1": {"ad": "KOLAY", "can": 5, "hiz": 0.75, "renk": "#2ecc71"},
    "2": {"ad": "NORMAL", "can": 3, "hiz": 1.0, "renk": "#f1c40f"},
    "3": {"ad": "ZOR", "can": 2, "hiz": 1.3, "renk": "#e74c3c"},
}

SESLER = {
    "topla": [(880, 60), (1320, 80)],
    "hasar": [(220, 150)],
    "gecis": [(520, 80), (660, 80), (880, 120)],
    "zafer": [(660, 120), (880, 120), (1100, 250)],
    "ped0": [(330, 150)],
    "ped1": [(392, 150)],
    "ped2": [(494, 150)],
    "ped3": [(587, 150)],
}

REKOR_DOSYASI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rekor.txt")


def ses(ad):
    """Sesi ayrı bir iş parçacığında çalar, böylece oyun donmaz."""
    if winsound is None or not oyun["ses_acik"]:
        return

    def cal():
        for frekans, sure in SESLER[ad]:
            try:
                winsound.Beep(frekans, sure)
            except RuntimeError:
                return  # bilgisayarda ses aygıtı yoksa sessiz devam et

    threading.Thread(target=cal, daemon=True).start()


def rekor_oku():
    try:
        with open(REKOR_DOSYASI, encoding="utf-8") as dosya:
            return int(dosya.read())
    except (OSError, ValueError):
        return 0


def rekor_yaz(puan):
    try:
        with open(REKOR_DOSYASI, "w", encoding="utf-8") as dosya:
            dosya.write(str(puan))
    except OSError:
        pass  # dosya yazılamasa da oyun çalışmaya devam eder


def ayar():
    """Seçili zorluğun ayarlarını döndürür."""
    return ZORLUKLAR[oyun["zorluk"]]


def yeni_oyun():
    oyun.update(can=ayar()["can"], puan=0, t=0, duraklat=False,
                hasar_sayisi=0, hata=0, kristal=0, basarimlar=[])
    basla("istasyon")


def basarimlari_hesapla(sonuc):
    """Oyun sonunda kazanılan rozetleri listeler."""
    liste = []
    if sonuc != "kazandi":
        return liste
    if oyun["hasar_sayisi"] == 0:
        liste.append("DOKUNULMAZ: Hiç hasar almadın")
    if oyun["hata"] == 0:
        liste.append("FİL HAFIZASI: Reaktörde hata yapmadın")
    if oyun["kristal"] >= 10:
        liste.append("VERİ AVCISI: En az 10 kristal topladın")
    if oyun["t"] < 60 * 150:
        liste.append("ŞİMŞEK: Oyunu 150 saniyeden kısa sürede bitirdin")
    if oyun["zorluk"] == "3":
        liste.append("EFSANE: Zor modda kazandın")
    return liste


# ---------------------------------------------------------------------------
# SAHNE 4: KAÇIŞ
# ---------------------------------------------------------------------------
KACIS_SURESI = 60 * 30  # 30 saniye


def kacis_kur():
    oyun.update(x=400, y=500, sure=0, meteorlar=[], kristaller=[])


def meteor_ekle():
    yaricap = random.randint(14, 34)
    hiz = random.uniform(3, 6) * ayar()["hiz"]
    oyun["meteorlar"].append({
        "x": random.randint(20, W - 20),
        "y": -yaricap,
        "r": yaricap,
        "vx": random.uniform(-1, 1),
        "vy": hiz,
    })


def kacis_guncelle():
    yuru(6)
    oyun["sure"] += 1
    ben = (oyun["x"], oyun["y"])

    # süre ilerledikçe meteorlar sıklaşır
    aralik = max(10, 28 - oyun["sure"] // 100)
    if oyun["sure"] % aralik == 0:
        meteor_ekle()
    if oyun["sure"] % 75 == 0:
        oyun["kristaller"].append([random.randint(30, W - 30), -20])

    for meteor in oyun["meteorlar"][:]:
        meteor["x"] += meteor["vx"]
        meteor["y"] += meteor["vy"]
        if math.dist(ben, (meteor["x"], meteor["y"])) < meteor["r"] + 10:
            oyun["meteorlar"].remove(meteor)
            hasar()
        elif meteor["y"] > H + 40:
            oyun["meteorlar"].remove(meteor)

    for kristal in oyun["kristaller"][:]:
        kristal[1] += 3
        if math.dist(ben, kristal) < 28:
            oyun["kristaller"].remove(kristal)
            oyun["kristal"] += 1
            oyun["puan"] += 150
            patlat(*kristal, "#00ffee", 15)
            ses("topla")
        elif kristal[1] > H:
            oyun["kristaller"].remove(kristal)

    if oyun["sure"] >= KACIS_SURESI and oyun["sahne"] == "kacis":
        bitir("kazandi")


def kacis_ciz():
    # yıldızları çizgiye çevirerek hız hissi verilir
    for x, y, boy in yildizlar:
        c.create_line(x, y, x, y + boy * 14, fill="#556699")

    for meteor in oyun["meteorlar"]:
        x, y, r = meteor["x"], meteor["y"], meteor["r"]
        daire(x, y - r * 0.8, r * 0.6, "#ff7b25")
        daire(x, y, r, "#6d5a4c")
        daire(x - r * 0.3, y - r * 0.2, r * 0.25, "#4a3c33")
        daire(x + r * 0.35, y + r * 0.3, r * 0.18, "#4a3c33")

    for x, y in oyun["kristaller"]:
        c.create_polygon(x, y - 14, x + 10, y, x, y + 14, x - 10, y,
                         fill="#00ffee", outline="white")

    # astronotun sırt roketi alevi
    x, y = oyun["x"], oyun["y"]
    alev = random.randint(14, 30)
    c.create_polygon(x - 15, y + 10, x - 9, y + 10, x - 12, y + 10 + alev, fill="#ffaa00")
    oyuncu()

    oran = oyun["sure"] / KACIS_SURESI
    c.create_rectangle(200, 45, 600, 57, outline="white")
    c.create_rectangle(200, 45, 200 + 400 * oran, 57, fill="#2ecc71", outline="")
    yaz("SAHNE 4: Meteor yağmurundan kaç!", 22)
    yaz(f"Kristal: {oyun['kristal']}", 75, "#00ffee", 12)


# ---------------------------------------------------------------------------
# MENÜ, DURAKLATMA VE SONUÇ EKRANI EKLERİ
# ---------------------------------------------------------------------------
def menu_tusu(k):
    """Menüdeki zorluk ve ses tuşlarını işler."""
    if k in ZORLUKLAR:
        oyun["zorluk"] = k
        ses("topla")
    elif k == "m":
        oyun["ses_acik"] = not oyun["ses_acik"]


def menu_eki():
    secili = ayar()
    yaz(f"Zorluk (1/2/3): {secili['ad']}  -  {secili['can']} can", 440, secili["renk"], 16)
    durum = "AÇIK" if oyun["ses_acik"] else "KAPALI"
    yaz(f"M: Ses {durum}    P: Duraklat", 525, "#aab", 12)
    yaz(f"En yüksek puan: {oyun['rekor']}", 560, "#f1c40f", 14)


def duraklat_ekrani():
    c.create_rectangle(150, 150, 650, 450, fill="#05070f", outline="#f1c40f", width=3)
    yaz("DURAKLATILDI", 200, "#f1c40f", 30)
    yaz("WASD / Oklar : Hareket", 260)
    yaz("SHIFT : Koş", 290)
    yaz("SPACE : Ateş et", 320)
    yaz("1-4 veya fare : Reaktör", 350)
    yaz("P : Devam    ESC : Ana menü", 410, "#2ecc71")


def sonuc_eki():
    saniye = oyun["t"] // 60
    yaz(f"Süre: {saniye} sn   Hasar: {oyun['hasar_sayisi']}   Kristal: {oyun['kristal']}", 350)
    for sira, metin in enumerate(oyun["basarimlar"]):
        yaz("★ " + metin, 385 + sira * 24, "#f1c40f", 12)
    yaz("ENTER: tekrar oyna    ESC: ana menü", 540, "#2ecc71")


oyun.update(zorluk="2", ses_acik=True, duraklat=False, rekor=rekor_oku(),
            hasar_sayisi=0, hata=0, kristal=0, basarimlar=[])


def dongu():
    guncelle()
    ciz()
    pencere.after(16, dongu)


pencere.bind("<KeyPress>", tus)
pencere.bind("<KeyRelease>", lambda o: basili.discard(o.keysym.lower()))
c.bind("<Button-1>", tikla)
dongu()
pencere.mainloop()
