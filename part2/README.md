# صف نوبت آزمایشگاه

از همین پوشه اجرا کنید. در فایل محلی `.env`، مقدار `APP_PORT=8000` بگذارید.

```sh
python -m pip install -r requirements-dev.txt
pytest
docker compose up -d --build --scale app=3
python tools/concurrent_join.py --url http://localhost:8000 --drain
```

تست‌های فایل‌محور را در Linux اجرا کنید. برای اجرای مستقیم تک‌نسخه‌ای از `docker compose -f compose.yaml -f compose.single.yaml up -d --build` استفاده کنید. برای Postman، مجموعهٔ پوشهٔ postman را وارد کنید و baseUrl را مطابق APP_PORT تنظیم کنید.

نسخهٔ Redis را با نام پروژه و پورت متفاوت بالا بیاورید. تنظیمات نمونه در .env.example است.

```sh
APP_PORT=8010 docker compose -p hw2-redis -f compose.yaml -f compose.redis.yaml up -d --build --scale app=3
python tools/concurrent_join.py --url http://localhost:8010 --drain
```

Prometheus روی localhost:9090 است. گزینهٔ redis فقط در Compose دوم فعال می‌شود. برای تکرار آزمایش قبل از قفل، commit اولیهٔ بخش دوم را در پوشهٔ جدا باز کنید و با volume آزمایشی خالی اجرا کنید.
