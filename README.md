# ShadowNode
Shadow Node — это консольный комбайн для OSINT-разведки. Инструмент объединяет в себе поиск по соцсетям, анализ доменов, сканирование портов, брутфорс поддоменов и работу с метаданными. Минимум зависимостей, максимум функционала прямо в твоем терминале.


Установка
​Для Termux (Android)
​Открой Termux и выполни команды по очереди:
pkg update && pkg upgrade -y
pkg install python git nmap clang libxml2 libxslt pkg-config -y
git clone https://github.com/Frasick/ShadowNode.git
cd ShadowNode
pip install -r requirements.txt
python3 ShadowNode.py


Для Linux (Debian/Ubuntu/Kali)
pkg update && pkg upgrade -y
pkg install python git nmap clang libxml2 libxslt pkg-config -y
git clone https://github.com/Frasick/ShadowNode.git
cd ShadowNode
pip install -r requirements.txt
python3 ShadowNode.py


Для Linux (Arch Linux)
sudo pacman -Syu --needed python python-pip git nmap libxml2 libxslt
git clone https://github.com/Frasick/ShadowNode.git
cd ShadowNode
pip install -r requirements.txt --break-system-packages
python ShadowNode.py


Модули
​Система включает 15 инструментов для разведки:
​Username Recon: Глобальный поиск по популярным площадкам.
​IP Intelligence: Данные о провайдере и локации.
​Breach Checker: Проверка паролей по базам утечек.
​Deep Phone Probe: Поиск привязанных номеров телефонов.
​Leak Miner: Инструмент для поиска по твоим локальным дампам.
​Auto Inspector: Поиск данных по госномеру автомобиля.
​Telegram Tracker: Отслеживание активности пользователя по ID.
​Web Crawler: Автоматизированный сбор данных (email/phone) со страниц.
​Digital Detective: Вытягивание EXIF/GPS данных из изображений.
​Sherlock & Nmap Integration: Удобный вызов внешних инструментов.
​Whois & DNS: Техническая разведка доменов.
​Document Meta: Анализ метаданных PDF и DOCX.
​Subdomain Enumerator: Поиск скрытых поддоменов.
​⚠️ Отказ от ответственности
​Данный софт предназначен исключительно для образовательных целей и тестирования собственных систем безопасности. Автор не несет ответственности за любой незаконный или вредоносный контент, созданный с помощью этого инструмента. Используйте с умом.
