import requests
from bs4 import BeautifulSoup
import re
import os
from django.core.management.base import BaseCommand
from hardware.models import Motherboard

class Command(BaseCommand):
    help = 'Importuje płyty główne z pliku mobo.txt z potwierdzeniem użytkownika'

    def handle(self, *args, **kwargs):
        file_path = 'mobo.txt'
        if not os.path.exists(file_path):
            self.stdout.write(self.style.ERROR("Brak pliku mobo.txt!"))
            return

        with open(file_path, 'r') as f:
            links = [line.strip() for line in f if line.strip()]

        self.stdout.write(f"--- Znaleziono {len(links)} linków. Rozpoczynamy... ---")

        for url in links:
            try:
                data = self.scrape_morele_mobo(url)
                if not data:
                    self.stdout.write(self.style.ERROR(f"Nie udało się pobrać danych z: {url}"))
                    continue

                # --- PREZENTACJA DANYCH ---
                self.stdout.write("\n" + "="*50)
                self.stdout.write(f"NAZWA:    {data['name']}")
                self.stdout.write(f"SOCKET:   {data['socket']}")
                self.stdout.write(f"CHIPSET:  {data['chipset']}")
                self.stdout.write(f"RAM:      {data['ram_type']} ({data['ram_slots']} sloty)")
                
                # Kolorujemy wynik M.2, żeby rzucał się w oczy
                if data['m2_slots'] > 0:
                    m2_info = self.style.SUCCESS(f"{data['m2_slots']} szt.")
                else:
                    m2_info = self.style.WARNING("0 szt. (Nie wykryto!)")
                
                self.stdout.write(f"M.2 SLOTY: {m2_info}")
                self.stdout.write("-" * 50)

                # --- INTERAKCJA ---
                user_input = input("Czy zapisać tę płytę? (y/n/q-wyjście): ").strip().lower()

                if user_input == 'q':
                    self.stdout.write("Przerwano przez użytkownika.")
                    break
                
                if user_input == 'y':
                    obj, created = Motherboard.objects.update_or_create(
                        name=data['name'],
                        defaults={
                            'manufacturer': data['manufacturer'],
                            'price': data['price'],
                            'image': data['image'],
                            'shop_url': data['shop_url'],
                            'socket': data['socket'],
                            'chipset': data['chipset'],
                            'ram_type': data['ram_type'],
                            'form_factor': data['form_factor'],
                            'ram_slots': data['ram_slots'],
                            'm2_slots': data['m2_slots'],
                        }
                    )
                    action = "DODANO" if created else "ZAKTUALIZOWANO"
                    self.stdout.write(self.style.SUCCESS(f"-> Sukces: {action}"))
                else:
                    self.stdout.write(self.style.WARNING("-> Pominięto."))

            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Wyjątek przy {url}: {e}"))

    def scrape_morele_mobo(self, url):
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}
        try:
            resp = requests.get(url, headers=headers, timeout=10)
            if resp.status_code != 200: return None
            soup = BeautifulSoup(resp.content, 'html.parser')
            
            # 1. Podstawy
            name_tag = soup.find('h1', class_='prod-name')
            raw_name = name_tag.text.strip() if name_tag else "Nieznany"
            formatted_name = raw_name.replace("Płyta główna ", "").strip()
            
            content_div = soup.find('div', class_='product-content')
            manufacturer = content_div['data-product-brand'] if content_div else "Nieznany"
            
            price_div = soup.find(id="product_price")
            price = float(price_div['data-price']) if (price_div and 'data-price' in price_div.attrs) else 0.0
            
            img_tag = soup.find('meta', property='og:image')
            image = img_tag['content'] if img_tag else ""

            # 2. Budowanie słownika specyfikacji
            specs = {}
            # Pobieramy wszystko co jest w tabelkach specyfikacji
            for row in soup.select('.specification__row'):
                n = row.select_one('.specification__name')
                v = row.select_one('.specification__value')
                if n and v:
                    key = n.text.strip()
                    val = v.text.strip()
                    specs[key] = val

            # 3. Wyciąganie danych
            raw_socket = specs.get("Gniazdo procesora", "-")
            socket = raw_socket.replace("Socket ", "").strip()
            chipset = specs.get("Chipset płyty", "-")
            
            raw_ram = specs.get("Standard pamięci", "DDR4")
            ram_type = "DDR5" if "DDR5" in raw_ram else "DDR4"
            
            try:
                ram_slots = int(re.search(r'\d+', specs.get("Liczba slotów pamięci", "4")).group())
            except: ram_slots = 4

            # --- NOWA LOGIKA M.2 ---
            # Morele chowa to w polu "Złącza napędów" w formacie "M.2 slot x3"
            m2_slots = 0
            
            # Sprawdzamy pole "Złącza napędów"
            drive_connectors = specs.get("Złącza napędów", "")
            
            # Szukamy wzorca: "M.2 slot x(cyfra)"
            match = re.search(r'M\.2 slot x(\d+)', drive_connectors)
            if match:
                m2_slots = int(match.group(1))
            else:
                # Czasami jest zapisane jako "M.2 x(cyfra)"
                match_alt = re.search(r'M\.2 x(\d+)', drive_connectors)
                if match_alt:
                    m2_slots = int(match_alt.group(1))
                else:
                    # Ostatnia deska ratunku: Jeśli to AM5/LGA1700, to na 99% ma chociaż 2 sloty
                    # Ale w trybie interaktywnym lepiej pokazać 0, żebyś Ty zadecydował czy poprawić w bazie ręcznie
                    if socket in ["AM5", "LGA1700"]:
                        # Opcjonalnie: możemy zgadywać, ale lepiej być szczerym
                        pass 

            # Format
            raw_format = specs.get("Standard płyty", "ATX").lower()
            form_factor = "ATX"
            if "micro" in raw_format or "uatx" in raw_format or "matx" in raw_format:
                form_factor = "mATX"
            elif "mini" in raw_format or "itx" in raw_format:
                form_factor = "ITX"

            return {
                "name": formatted_name,
                "manufacturer": manufacturer,
                "price": price,
                "image": image,
                "shop_url": url,
                "socket": socket,
                "chipset": chipset,
                "ram_type": ram_type,
                "form_factor": form_factor,
                "ram_slots": ram_slots,
                "m2_slots": m2_slots
            }
        except Exception:
            return None