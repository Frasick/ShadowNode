import asyncio
import aiohttp
import requests
import sys
import os
import random
import glob
import urllib.parse
import hashlib
import re
import sqlite3
import json
import subprocess
from bs4 import BeautifulSoup
from aiohttp_socks import ProxyConnector
from colorama import init, Fore, Style
from telethon import TelegramClient, events

try:
    from PIL import Image
    from PIL.ExifTags import TAGS, GPSTAGS
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False
    print(f"{Fore.RED}[!] Внимание: Pillow не найдена. Модуль 9 ограничен.{Style.RESET_ALL}")

try:
    import whois
    WHOIS_AVAILABLE = True
except ImportError:
    WHOIS_AVAILABLE = False
    print(f"{Fore.RED}[!] Внимание: python-whois не найдена. Модуль 13 ограничен.{Style.RESET_ALL}")

try:
    import PyPDF2
    import docx
    DOC_AVAILABLE = True
except ImportError:
    DOC_AVAILABLE = False
    print(f"{Fore.RED}[!] Внимание: PyPDF2/python-docx не найдены. Модуль 14 ограничен.{Style.RESET_ALL}")

init(autoreset=True)


class DatabaseManager:
    def __init__(self, db_name='shadow_intel.db'):
        self.db_name = db_name
        self.setup()

    def setup(self):
        self.conn = sqlite3.connect(self.db_name)
        cursor = self.conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS intel (
                id INTEGER PRIMARY KEY, 
                target TEXT, 
                data TEXT, 
                source TEXT, 
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS tg_logs (
                id INTEGER PRIMARY KEY, 
                user_id TEXT, 
                chat_id TEXT, 
                message TEXT, 
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        self.conn.commit()

    def save_intel(self, target, data, source):
        cursor = self.conn.cursor()
        cursor.execute('INSERT INTO intel (target, data, source) VALUES (?, ?, ?)', (target, data, source))
        self.conn.commit()
        
    def save_tg_log(self, user_id, chat_id, message):
        cursor = self.conn.cursor()
        cursor.execute('INSERT INTO tg_logs (user_id, chat_id, message) VALUES (?, ?, ?)', (user_id, chat_id, message))
        self.conn.commit()


class ProxyManager:
    @staticmethod
    def get_fresh_proxies():
        print(f"{Fore.YELLOW}[*] Парсинг свежих SOCKS5 прокси из открытых источников...{Style.RESET_ALL}")
        url = "https://free-proxy-list.net/" 
        try:
            response = requests.get(url, timeout=10)
            soup = BeautifulSoup(response.text, 'html.parser')
            proxies = []
            for row in soup.find('table', id='proxylisttable').find('tbody').find_all('tr'):
                cols = row.find_all('td')
                if cols[4].text.lower() == 'socks5':
                    proxies.append(f"{cols[0].text}:{cols[1].text}")
            print(f"{Fore.GREEN}[+] Успешно получено {len(proxies[:30])} свежих прокси.{Style.RESET_ALL}")
            return proxies[:30]
        except Exception as e:
            print(f"{Fore.RED}[!] Ошибка парсинга прокси: {e}{Style.RESET_ALL}")
            return []


class ShadowEngine:
    def __init__(self):
        self.db = DatabaseManager()
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36'
        }

    async def fetch_with_retries(self, url, max_retries=10):
        proxy_list = ProxyManager.get_fresh_proxies()
        if not proxy_list:
            print(f"{Fore.YELLOW}[!] Список прокси пуст, пытаюсь выполнить прямой запрос...{Style.RESET_ALL}")
            
        for i in range(max_retries):
            proxy = random.choice(proxy_list) if proxy_list else None
            connector = ProxyConnector.from_url(f"socks5://{proxy}") if proxy else None
            
            try:
                async with aiohttp.ClientSession(connector=connector) as session:
                    async with session.get(url, headers=self.headers, timeout=15) as resp:
                        if resp.status == 200:
                            return await resp.text()
                        else:
                            raise Exception(f"Bad Status: {resp.status}")
            except Exception as e:
                print(f"{Fore.YELLOW}[-] Попытка {i+1} из {max_retries}: прокси {proxy or 'Direct'} не сработал. Ротация...{Style.RESET_ALL}")
                continue
                
        print(f"{Fore.RED}[!] Все попытки исчерпаны. Не удалось получить данные по: {url}{Style.RESET_ALL}")
        return None

    def show_help(self):
        help_data = {
            "1": "Username Recon: Ищет никнейм в крупных соцсетях (GitHub, TG, TikTok, Steam, VK).",
            "2": "IP Intelligence: Определяет провайдера, город и страну владельца IP-адреса.",
            "3": "Breach Checker: Проверяет пароли по базе хешей HaveIBeenPwned.",
            "4": "Deep Phone Probe: Ищет упоминания никнейма в поисковиках для обнаружения номеров.",
            "5": "Leak Miner: Поиск по локальным базам данных (txt/csv дампам).",
            "6": "Auto Inspector: Генерирует дорки и ссылки для поиска авто по госномеру.",
            "7": "Telegram Tracker: Мониторит активность конкретного User ID в чатах через Telethon.",
            "8": "Web Crawler: Автоматический глубокий обход ссылок на сайте для поиска телефонов и email.",
            "9": "Digital Detective: Сканирует изображения, вытаскивает EXIF и генерирует ссылки на Карты по GPS.",
            "10": "Export JSON Graph: Выгружает данные из SQLite в структурированный граф для Gephi.",
            "11": "Sherlock Search: Интеграция внешней утилиты Sherlock для глобального поиска по 300+ сайтам.",
            "12": "Nmap Scan: Быстрое сканирование открытых портов цели с определением сервисов.",
            "13": "Whois & DNS Recon: Анализ доменного имени, регистратора, даты создания и NS-серверов.",
            "14": "Document Meta Extractor: Извлечение скрытых метаданных (автор, софт, даты) из PDF и DOCX.",
            "15": "Subdomain Enumerator: Асинхронный брутфорс поддоменов для выявления скрытой инфраструктуры."
        }
        print(f"\n{Fore.YELLOW}--- СИСТЕМА ПОМОЩИ SHADOW NODE ---{Style.RESET_ALL}")
        for k, v in help_data.items():
            print(f"{Fore.CYAN}[{k}]{Style.RESET_ALL} {v}")

    async def run_username_recon(self, username):
        print(f"\n{Fore.MAGENTA}[*] Username Recon | Таргет: {username}{Style.RESET_ALL}")
        sites = {
            "GitHub": f"https://github.com/{username}",
            "Telegram": f"https://t.me/{username}",
            "TikTok": f"https://www.tiktok.com/@{username}",
            "Steam": f"https://steamcommunity.com/id/{username}",
            "VK": f"https://vk.com/{username}"
        }
        for name, url in sites.items():
            print(f"{Fore.YELLOW}[*] Проверка {name}...{Style.RESET_ALL}")
            text = await self.fetch_with_retries(url, max_retries=5)
            if text:
                if "Page Not Found" not in text and "404" not in text:
                    print(f"{Fore.GREEN}[+]{Style.RESET_ALL} Найден профиль {name}: {url}")
                    self.db.save_intel(username, f"Profile: {name}", url)

    def get_ip_info(self, ip):
        print(f"\n{Fore.MAGENTA}[*] IP Intelligence | Таргет: {ip}{Style.RESET_ALL}")
        try:
            r = requests.get(f"http://ip-api.com/json/{ip}", timeout=10)
            data = r.json()
            if data.get('status') == 'success':
                info = f"Провайдер: {data.get('isp')} | Локация: {data.get('city')}, {data.get('country')}"
                print(f"{Fore.GREEN}[+]{Style.RESET_ALL} {info}")
                self.db.save_intel(ip, "IP Data", info)
            else:
                print(f"{Fore.RED}[!] Ошибка API или IP не найден{Style.RESET_ALL}")
        except Exception as e:
            print(f"{Fore.RED}[!] Ошибка соединения: {e}{Style.RESET_ALL}")

    def check_password_leak(self, password):
        print(f"\n{Fore.MAGENTA}[*] Breach Checker | Проверка пароля{Style.RESET_ALL}")
        sha1_pwd = hashlib.sha1(password.encode('utf-8')).hexdigest().upper()
        prefix, suffix = sha1_pwd[:5], sha1_pwd[5:]
        try:
            r = requests.get(f"https://api.pwnedpasswords.com/range/{prefix}", timeout=10)
            if r.status_code == 200:
                hashes = (line.split(':') for line in r.text.splitlines())
                for h, count in hashes:
                    if h == suffix:
                        print(f"{Fore.RED}[!!!] ВНИМАНИЕ: Пароль скомпрометирован {count} раз!{Style.RESET_ALL}")
                        self.db.save_intel("Password Hash", sha1_pwd, f"Leaked {count} times")
                        return
                print(f"{Fore.GREEN}[+] Пароль чист в базе HIBP.{Style.RESET_ALL}")
        except Exception as e:
            print(f"{Fore.RED}[!] Ошибка соединения с HIBP: {e}{Style.RESET_ALL}")

    async def run_phone_probe(self, username):
        print(f"\n{Fore.MAGENTA}[*] Deep Phone Probe | Таргет: @{username}{Style.RESET_ALL}")
        urls = [
            f"https://html.duckduckgo.com/html/?q=%22@{username}%22+phone",
            f"https://html.duckduckgo.com/html/?q=%22@{username}%22+номер",
            f"https://pastebin.com/search?q={username}"
        ]
        
        for url in urls:
            print(f"{Fore.YELLOW}[*] Сканирование: {url}{Style.RESET_ALL}")
            text = await self.fetch_with_retries(url, max_retries=10)
            if text:
                matches = re.findall(r'(\+7\d{10}|8\d{10})', text)
                for m in set(matches):
                    print(f"{Fore.RED}[!!!] НАЙДЕН ВОЗМОЖНЫЙ НОМЕР: {m}{Style.RESET_ALL}")
                    print(f"      -> Источник: {url}")
                    self.db.save_intel(username, m, url)

    def search_local_dump(self, dump_path, target):
        print(f"\n{Fore.MAGENTA}[*] Leak Miner | Поиск '{target}' в базе {dump_path}...{Style.RESET_ALL}")
        if not os.path.exists(dump_path):
            print(f"{Fore.RED}[!] Файл базы не найден по указанному пути.{Style.RESET_ALL}")
            return
            
        try:
            with open(dump_path, 'r', encoding='utf-8', errors='ignore') as f:
                found = False
                for line_num, line in enumerate(f, 1):
                    if target.lower() in line.lower():
                        print(f"{Fore.RED}[MATCH] Строка {line_num}:{Style.RESET_ALL} {line.strip()}")
                        self.db.save_intel(target, line.strip(), f"Local Dump: {dump_path}")
                        found = True
                if not found:
                    print(f"{Fore.YELLOW}[-] Совпадений не найдено.{Style.RESET_ALL}")
        except Exception as e:
            print(f"{Fore.RED}[!] Ошибка чтения файла: {e}{Style.RESET_ALL}")

    async def check_auto_nomer(self, nomer):
        print(f"\n{Fore.MAGENTA}[*] Auto Inspector | Таргет: {nomer}{Style.RESET_ALL}")
        search_url = f"https://nomerogram.ru/s/{urllib.parse.quote(nomer)}"
        print(f"{Fore.GREEN}[>] Ссылка для ручного анализа фото авто: {search_url}{Style.RESET_ALL}")
        self.db.save_intel(nomer, "Auto Search Link", search_url)
        
        print(f"{Fore.CYAN}[>] Дорки для Google (искать упоминания номера в документах):{Style.RESET_ALL}")
        print(f"    1. \"{nomer}\" filetype:pdf")
        print(f"    2. \"{nomer}\" site:gibdd.ru OR site:fssp.gov.ru")

    async def telegram_tracker(self, api_id, api_hash, target_user_id):
        print(f"\n{Fore.MAGENTA}[*] Telegram Tracker | Инициализация...{Style.RESET_ALL}")
        client = TelegramClient('shadow_session', api_id, api_hash)
        
        @client.on(events.NewMessage)
        async def handler(event):
            sender = await event.get_sender()
            if sender and str(sender.id) == str(target_user_id):
                chat = await event.get_chat()
                chat_title = getattr(chat, 'title', 'Private Chat')
                log_msg = f"Target {sender.id} sent message in {chat_title}: {event.text}"
                print(f"{Fore.RED}[!!!] ТАРГЕТ ОБНАРУЖЕН:{Style.RESET_ALL} {log_msg}")
                self.db.save_tg_log(str(sender.id), str(chat_title), event.text)
        
        print(f"{Fore.GREEN}[+] Трекер запущен. Ожидание активности таргета (Ctrl+C для остановки)...{Style.RESET_ALL}")
        await client.start()
        await client.run_until_disconnected()

    def extract_links(self, html_content):
        soup = BeautifulSoup(html_content, 'html.parser')
        links = set()
        for a in soup.find_all('a', href=True):
            url = a['href']
            if url.startswith('http'):
                links.add(url)
        return list(links)

    async def run_crawler(self, url, depth=1):
        print(f"\n{Fore.MAGENTA}[*] Web Crawler | Сканирование: {url} (Глубина: {depth}){Style.RESET_ALL}")
        html = await self.fetch_with_retries(url, max_retries=3)
        if not html:
            return

        phones = re.findall(r'(\+7\d{10}|8\d{10})', html)
        emails = re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', html)

        for p in set(phones):
            print(f"{Fore.GREEN}[+ CRAWLER FOUND PHONE]{Style.RESET_ALL} {p}")
            self.db.save_intel(url, "Phone found by Crawler", p)
            
        for e in set(emails):
            print(f"{Fore.GREEN}[+ CRAWLER FOUND EMAIL]{Style.RESET_ALL} {e}")
            self.db.save_intel(url, "Email found by Crawler", e)

        if depth > 0:
            links = self.extract_links(html)
            for link in links[:5]:
                await self.run_crawler(link, depth - 1)

    def get_geotagging(self, exif_data):
        if not exif_data: return None
        geo = {}
        for (idx, tag) in TAGS.items():
            if tag == 'GPSInfo':
                if idx not in exif_data: return None
                for (key, val) in GPSTAGS.items():
                    if key in exif_data[idx]:
                        geo[val] = exif_data[idx][key]
        return geo

    def get_decimal_from_dms(self, dms, ref):
        try:
            degrees = float(dms[0])
            minutes = float(dms[1])
            seconds = float(dms[2])
            decimal = degrees + (minutes / 60.0) + (seconds / 3600.0)
            if ref in ['S', 'W']: decimal = -decimal
            return decimal
        except:
            return 0.0

    def digital_detective(self, folder_path):
        if not PIL_AVAILABLE:
            print(f"{Fore.RED}[!] Ошибка: Библиотека Pillow не установлена.{Style.RESET_ALL}")
            return
            
        print(f"\n{Fore.MAGENTA}[*] Digital Detective | Сканирование папки: {folder_path}{Style.RESET_ALL}")
        if not os.path.exists(folder_path):
            print(f"{Fore.RED}[!] Путь к папке не существует.{Style.RESET_ALL}")
            return
            
        images = glob.glob(os.path.join(folder_path, "*.[jJ][pP]*[gG]"))
        if not images:
            print(f"{Fore.YELLOW}[-] Изображений формата JPG/JPEG не обнаружено.{Style.RESET_ALL}")
            return

        for img_path in images:
            try:
                img = Image.open(img_path)
                exif = img._getexif()
                filename = os.path.basename(img_path)
                
                if not exif:
                    continue
                    
                print(f"\n{Fore.YELLOW}[i] Анализ файла: {filename}{Style.RESET_ALL}")
                
                for (k, v) in exif.items():
                    tag = TAGS.get(k, k)
                    if tag == 'Model': print(f"   -> Устройство: {v}")
                    if tag == 'DateTime': print(f"   -> Время: {v}")
                
                gps = self.get_geotagging(exif)
                if gps and 'GPSLatitude' in gps and 'GPSLongitude' in gps:
                    lat = self.get_decimal_from_dms(gps['GPSLatitude'], gps['GPSLatitudeRef'])
                    lon = self.get_decimal_from_dms(gps['GPSLongitude'], gps['GPSLongitudeRef'])
                    map_url = f"https://www.google.com/maps?q={lat},{lon}"
                    print(f"{Fore.GREEN}   [!!!] GPS НАЙДЕН: {lat}, {lon}{Style.RESET_ALL}")
                    print(f"   -> Карта: {map_url}")
                    self.db.save_intel(filename, f"GPS: {lat},{lon}", map_url)
            except Exception as e:
                print(f"{Fore.RED}[!] Ошибка чтения {img_path}: {e}{Style.RESET_ALL}")

    def export_to_graph(self, filename="shadow_graph.json"):
        print(f"\n{Fore.MAGENTA}[*] Паутина связей | Генерация графа из БД...{Style.RESET_ALL}")
        try:
            cursor = self.db.conn.cursor()
            cursor.execute("SELECT target, data, source FROM intel")
            rows = cursor.fetchall()
            
            if not rows:
                print(f"{Fore.YELLOW}[-] База данных пуста.{Style.RESET_ALL}")
                return
                
            nodes = {}
            edges = []
            
            for target, data, source in rows:
                if target not in nodes:
                    nodes[target] = {"id": target, "label": target, "group": "Target/Query"}
                if data not in nodes:
                    nodes[data] = {"id": data, "label": data, "group": "Found Intel"}
                    
                edges.append({
                    "from": target,
                    "to": data,
                    "label": source
                })
                
            graph_data = {
                "nodes": list(nodes.values()),
                "edges": edges
            }
            
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(graph_data, f, indent=4, ensure_ascii=False)
                
            print(f"{Fore.GREEN}[+] Граф успешно экспортирован в файл: {filename}{Style.RESET_ALL}")
        except Exception as e:
            print(f"{Fore.RED}[!] Ошибка экспорта графа: {e}{Style.RESET_ALL}")

    def run_sherlock(self, username):
        print(f"\n{Fore.MAGENTA}[*] Sherlock | Глобальный поиск: {username}{Style.RESET_ALL}")
        try:
            subprocess.run(["sherlock", username, "--timeout", "5"], check=True)
            print(f"{Fore.GREEN}[+] Sherlock завершил работу.{Style.RESET_ALL}")
        except FileNotFoundError:
            print(f"{Fore.RED}[!] Sherlock не найден. Установите: pip install sherlock{Style.RESET_ALL}")
        except Exception as e:
            print(f"{Fore.RED}[!] Ошибка Sherlock: {e}{Style.RESET_ALL}")

    def run_nmap(self, target_ip):
        print(f"\n{Fore.MAGENTA}[*] Nmap | Быстрое сканирование: {target_ip}{Style.RESET_ALL}")
        try:
            result = subprocess.run(["nmap", "-F", "-sV", target_ip], capture_output=True, text=True)
            print(result.stdout)
            self.db.save_intel(target_ip, "Nmap Scan Result", "Check terminal logs")
        except FileNotFoundError:
            print(f"{Fore.RED}[!] Nmap не установлен. Установите: pkg install nmap{Style.RESET_ALL}")
        except Exception as e:
            print(f"{Fore.RED}[!] Ошибка Nmap: {e}{Style.RESET_ALL}")

    def run_whois(self, domain):
        if not WHOIS_AVAILABLE:
            print(f"{Fore.RED}[!] Библиотека python-whois не установлена.{Style.RESET_ALL}")
            return
        print(f"\n{Fore.MAGENTA}[*] Whois & DNS | Анализ: {domain}{Style.RESET_ALL}")
        try:
            w = whois.whois(domain)
            print(f"{Fore.GREEN}[+] Регистратор:{Style.RESET_ALL} {w.registrar}")
            print(f"{Fore.GREEN}[+] Дата создания:{Style.RESET_ALL} {w.creation_date}")
            print(f"{Fore.GREEN}[+] Организация:{Style.RESET_ALL} {w.org}")
            print(f"{Fore.GREEN}[+] NS Сервера:{Style.RESET_ALL} {w.name_servers}")
            self.db.save_intel(domain, "Whois Data", str(w.registrar))
        except Exception as e:
            print(f"{Fore.RED}[!] Ошибка Whois: {e}{Style.RESET_ALL}")

    def document_meta(self, filepath):
        if not DOC_AVAILABLE:
            print(f"{Fore.RED}[!] Библиотеки PyPDF2 и python-docx не установлены.{Style.RESET_ALL}")
            return
        print(f"\n{Fore.MAGENTA}[*] Анализ метаданных: {filepath}{Style.RESET_ALL}")
        if not os.path.exists(filepath):
            print(f"{Fore.RED}[!] Файл не найден.{Style.RESET_ALL}")
            return
            
        try:
            if filepath.endswith('.pdf'):
                with open(filepath, 'rb') as f:
                    reader = PyPDF2.PdfReader(f)
                    meta = reader.metadata
                    if meta:
                        for k, v in meta.items():
                            print(f"  {Fore.YELLOW}{k}:{Style.RESET_ALL} {v}")
                        self.db.save_intel(filepath, "PDF Metadata", str(meta))
                    else:
                        print(f"{Fore.YELLOW}[-] Метаданные пусты.{Style.RESET_ALL}")
                        
            elif filepath.endswith('.docx'):
                doc = docx.Document(filepath)
                core_props = doc.core_properties
                meta = {
                    "Автор": core_props.author,
                    "Создано": core_props.created,
                    "Изменено": core_props.modified,
                    "Кем сохранено": core_props.last_modified_by
                }
                for k, v in meta.items():
                    if v: print(f"  {Fore.YELLOW}{k}:{Style.RESET_ALL} {v}")
                self.db.save_intel(filepath, "DOCX Metadata", str(meta))
            else:
                print(f"{Fore.RED}[!] Неподдерживаемый формат. Только .pdf и .docx{Style.RESET_ALL}")
        except Exception as e:
            print(f"{Fore.RED}[!] Ошибка чтения файла: {e}{Style.RESET_ALL}")

    async def enum_subdomains(self, domain):
        print(f"\n{Fore.MAGENTA}[*] Subdomain Enumerator | Брутфорс: {domain}{Style.RESET_ALL}")
        subdomains_list = [
            'www', 'mail', 'ftp', 'admin', 'dev', 'test', 'api', 
            'blog', 'vpn', 'portal', 'secure', 'cpanel', 'webmail', 
            'staging', 'shop', 'cdn', 'app', 'auth', 'smtp', 'pop'
        ]
        
        async def check_subdomain(session, sub):
            url = f"http://{sub}.{domain}"
            try:
                async with session.get(url, timeout=5) as resp:
                    if resp.status < 400:
                        print(f"{Fore.GREEN}[+] Найден поддомен: {url} (Status: {resp.status}){Style.RESET_ALL}")
                        self.db.save_intel(domain, "Subdomain", url)
            except:
                pass

        async with aiohttp.ClientSession(headers=self.headers) as session:
            tasks = [check_subdomain(session, sub) for sub in subdomains_list]
            await asyncio.gather(*tasks)
        print(f"{Fore.GREEN}[+] Сканирование поддоменов завершено.{Style.RESET_ALL}")


async def main():
    engine = ShadowEngine()
    while True:
        print(f"{Fore.RED}")
        print(r"""
  _____ _               _ 
 / ____| |             | |
| (___ | |__   __ _  __| |
 \___ \| '_ \ / _` |/ _` |
 ____) | | | | (_| | (_| |
|_____/|_| |_|\__,_|\__,_|
 _   _           _      
| \ | | ___   __| | ___ 
|  \| |/ _ \ / _` |/ _ \
| . ` | (_) | (_| |  __/
|_|\_|\___/ \__,_|\___|
        """)
        print(f"    v15.0 | Engine: Shadow | Created By Obscure | Status: Online{Style.RESET_ALL}\n")

        print(f"[{Fore.CYAN}1{Style.RESET_ALL}] Username Recon (Поиск по соцсетям)")
        print(f"[{Fore.CYAN}2{Style.RESET_ALL}] IP Intelligence (Провайдер и Геолокация)")
        print(f"[{Fore.CYAN}3{Style.RESET_ALL}] Breach Checker (Утечки паролей)")
        print(f"[{Fore.CYAN}4{Style.RESET_ALL}] Deep Phone Probe (Scraping + Regex)")
        print(f"[{Fore.CYAN}5{Style.RESET_ALL}] Leak Miner (Поиск в локальном дампе)")
        print(f"[{Fore.CYAN}6{Style.RESET_ALL}] Auto Inspector (Парсинг по госномеру)")
        print(f"[{Fore.CYAN}7{Style.RESET_ALL}] Telegram Tracker (Слежка за активностью ID)")
        print(f"[{Fore.CYAN}8{Style.RESET_ALL}] Web Crawler (Сбор контактов по ссылкам)")
        print(f"[{Fore.CYAN}9{Style.RESET_ALL}] Digital Detective (Парсинг EXIF/GPS из фоток)")
        print(f"[{Fore.CYAN}10{Style.RESET_ALL}] Паутина связей (Экспорт БД в JSON Граф)")
        print(f"[{Fore.CYAN}11{Style.RESET_ALL}] Sherlock Search (Глобальный поиск ника)")
        print(f"[{Fore.CYAN}12{Style.RESET_ALL}] Nmap Scan (Быстрое сканирование портов)")
        print(f"[{Fore.CYAN}13{Style.RESET_ALL}] Whois & DNS Recon (Анализ домена)")
        print(f"[{Fore.CYAN}14{Style.RESET_ALL}] Document Meta Extractor (PDF/DOCX)")
        print(f"[{Fore.CYAN}15{Style.RESET_ALL}] Subdomain Enumerator (Брутфорс поддоменов)")
        print(f"[{Fore.CYAN}help{Style.RESET_ALL}] Вызов справки по модулям")
        print(f"[{Fore.CYAN}0{Style.RESET_ALL}] Exit")
        print("-" * 55)
        
        choice = input(f"{Fore.YELLOW}Shadow > {Style.RESET_ALL}").strip()
        
        if choice == 'help':
            engine.show_help()
            
        elif choice == '1':
            user = input(f"{Fore.CYAN}Таргет (никнейм): {Style.RESET_ALL}")
            if user: await engine.run_username_recon(user)
            
        elif choice == '2':
            ip = input(f"{Fore.CYAN}Таргет (IP IPv4): {Style.RESET_ALL}")
            if ip: engine.get_ip_info(ip)
            
        elif choice == '3':
            pwd = input(f"{Fore.CYAN}Пароль для проверки: {Style.RESET_ALL}")
            if pwd: engine.check_password_leak(pwd)
            
        elif choice == '4':
            user = input(f"{Fore.CYAN}Таргет (Telegram ник, без @): {Style.RESET_ALL}")
            if user: await engine.run_phone_probe(user)
            
        elif choice == '5':
            path = input(f"{Fore.CYAN}Путь к txt/csv файлу дампа: {Style.RESET_ALL}")
            target = input(f"{Fore.CYAN}Что ищем: {Style.RESET_ALL}")
            if path and target: engine.search_local_dump(path, target)
            
        elif choice == '6':
            nomer = input(f"{Fore.CYAN}Госномер (формат А123АА77): {Style.RESET_ALL}")
            if nomer: await engine.check_auto_nomer(nomer)
            
        elif choice == '7':
            api_id = input(f"{Fore.CYAN}API_ID: {Style.RESET_ALL}")
            api_hash = input(f"{Fore.CYAN}API_HASH: {Style.RESET_ALL}")
            target_id = input(f"{Fore.CYAN}Target User ID: {Style.RESET_ALL}")
            if api_id and api_hash and target_id:
                try: 
                    await engine.telegram_tracker(int(api_id), api_hash, target_id)
                except Exception as e: 
                    print(f"{Fore.RED}[!] Ошибка запуска трекера: {e}{Style.RESET_ALL}")
                    
        elif choice == '8':
            url = input(f"{Fore.CYAN}Начальный URL (с http://): {Style.RESET_ALL}")
            depth = input(f"{Fore.CYAN}Глубина обхода (число, обычно 1-3): {Style.RESET_ALL}")
            if url:
                d_val = int(depth) if depth.isdigit() else 1
                await engine.run_crawler(url, depth=d_val)
                
        elif choice == '9':
            folder = input(f"{Fore.CYAN}Путь к папке с фотографиями: {Style.RESET_ALL}")
            if folder: engine.digital_detective(folder)
            
        elif choice == '10':
            filename = input(f"{Fore.CYAN}Имя файла [по умолч. shadow_graph.json]: {Style.RESET_ALL}")
            engine.export_to_graph(filename if filename else "shadow_graph.json")
            
        elif choice == '11':
            user = input(f"{Fore.CYAN}Никнейм для Sherlock: {Style.RESET_ALL}")
            if user: engine.run_sherlock(user)
            
        elif choice == '12':
            ip = input(f"{Fore.CYAN}Целевой IP для сканирования: {Style.RESET_ALL}")
            if ip: engine.run_nmap(ip)
            
        elif choice == '13':
            domain = input(f"{Fore.CYAN}Домен (например, example.com): {Style.RESET_ALL}")
            if domain: engine.run_whois(domain)
            
        elif choice == '14':
            filepath = input(f"{Fore.CYAN}Путь к документу (.pdf или .docx): {Style.RESET_ALL}")
            if filepath: engine.document_meta(filepath)
            
        elif choice == '15':
            domain = input(f"{Fore.CYAN}Домен для поиска поддоменов (example.com): {Style.RESET_ALL}")
            if domain: await engine.enum_subdomains(domain)
            
        elif choice == '0':
            print(f"\n{Fore.RED}[SYSTEM] Завершение работы. Очистка кэша. Ядро спит...{Style.RESET_ALL}")
            break
            
        else:
            if choice != '': 
                print(f"{Fore.RED}[!] Неизвестный код операции. Введи help.{Style.RESET_ALL}")
        
        if choice not in ('7', '0'): 
            input(f"\n{Fore.YELLOW}[Нажми Enter для возврата в меню]{Style.RESET_ALL}")
            print("\n" * 20)

if __name__ == "__main__":
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print(f"\n\n{Fore.RED}[SYSTEM] Принудительный обрыв. Ядро остановлено.{Style.RESET_ALL}")
        sys.exit(0)
