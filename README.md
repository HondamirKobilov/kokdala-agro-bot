# Ko'kdala Agro Market Bot

## Ishga tushirish

### 1. Kutubxonalarni o'rnatish
```bash
pip install -r requirements.txt
```

### 2. .env fayl yaratish
```bash
cp .env.example .env
```
`.env` faylini oching va quyidagilarni to'ldiring:
```
BOT_TOKEN=BotFather dan olingan token
ADMIN_IDS=Sizning Telegram ID raqamingiz (t.me/userinfobot orqali bilib oling)
```

### 3. Botni ishga tushirish
```bash
python bot.py
```

---

## Loyiha strukturasi
```
kokdala_agro_bot/
├── bot.py              # Asosiy fayl
├── config.py           # Sozlamalar
├── database/
│   └── db.py           # SQLite ma'lumotlar bazasi
├── handlers/
│   ├── start.py        # /start buyrug'i
│   ├── dehqon.py       # Dehqon handlerlari
│   ├── savdogor.py     # Savdogor handlerlari
│   └── admin.py        # Admin handlerlari
├── keyboards/
│   └── keyboards.py    # Barcha klaviaturalar
├── states/
│   └── states.py       # FSM holatlari
└── requirements.txt
```

## Admin buyruqlari
- `/admin` — admin panel va statistika
- `/stats` — batafsil statistika
- `/alldehqon` — barcha dehqonlar ro'yxati
- `/allsavdogor` — barcha savdogorlar ro'yxati
- `/broadcast` — hamma foydalanuvchilarga xabar yuborish
