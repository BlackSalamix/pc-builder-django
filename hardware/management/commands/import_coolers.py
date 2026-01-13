import requests
from bs4 import BeautifulSoup
import re
import os
from django.core.management.base import BaseCommand
from hardware.models import CPUCooler

class Command(BaseCommand):
    help = 'Importuje chłodzenia CPU z pliku cooler.txt'

    def handle(self, *args, **kwargs):
        file_path = 'cooler.txt'
        if not os.path.exists(file_path):
            self.stdout.write(self.style.ERROR("Brak pliku cooler.txt!"))
            return

        with open(file_path, 'r') as f:
            links = [line.strip() for line in f if line.strip()]

        self.stdout.write(f"--- Przetwarzanie {len(links)} linków do chłodzeń... ---\n")

        for url in links:
            try:
                data = self.scrape_morele_cooler(url)
                
                if not data:
                    self.stdout.write(self.style.ERROR(f"Pominięto (błąd): {url}"))
                    continue

                # WERYFIKACJA
                self.stdout.write("\n" + "="*60)
                self.stdout.write(f" COOLER:       {data['name']}")
                self.stdout.write("="*60)
                self.stdout.write(f" 1. Typ:        {data['cooling_type']}")
                self.stdout.write(f" 2. Wysokość:   {data['height_mm']} mm (blok/wieża)")
                self.stdout.write(f" 3. Wentylator: {data['fan_size_mm']} mm")
                self.stdout.write(f" 4. Sockety:    {data['supported_sockets'][:60]}...")
                self.stdout.write(f" 5. Cena:       {data['price']:.2f} PLN".replace('.', ','))
                self.stdout.write("-" * 60)
                
                user_input = input("Zapisać? [y/N]: ")

                if user_input.lower() == 'y':
                    obj, created = CPUCooler.objects.update_or_create(
                        name=data['name'],
                        defaults={
                            'manufacturer': data['manufacturer'],
                            'price': data['price'],
                            'image': data['image'],
                            'shop_url': data['shop_url'],
                            'cooling_type': data['cooling_type'],
                            'height_mm': data['height_mm'],
                            'supported_sockets': data['supported_sockets'],
                            'max_tdp': data['max_tdp'],
                            'fan_size_mm': data['fan_size_mm'],
                        }
                    )
                    action = "UTWORZONO" if created else "ZAKTUALIZOWANO"
                    self.stdout.write(self.style.SUCCESS(f"OK! {action}"))
                else:
                    self.stdout.write(self.style.WARNING("Pominięto."))

            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Błąd przy linku {url}: {e}"))

    def scrape_morele_cooler(self, url):
        headers = {'User-Agent': 'Mozilla/5.0'}
        try:
            resp = requests.get(url, headers=headers, timeout=10)
            if resp.status_code != 200: return None
            soup = BeautifulSoup(resp.content, 'html.parser')
            
            # 1. Nazwa
            name_tag = soup.find('h1', class_='prod-name')
            raw_name = name_tag.text.strip() if name_tag else "Nieznany"
            
            # Usuwamy "Chłodzenie CPU " i "Chłodzenie wodne "
            temp_name = raw_name.replace("Chłodzenie CPU ", "").replace("Chłodzenie wodne ", "").strip()
            formatted_name = re.sub(r'\s*\(.*\)$', '', temp_name)
            
            # 2. Producent
            content_div = soup.find('div', class_='product-content')
            manufacturer = content_div['data-product-brand'] if content_div else "Nieznany"
            
            # 3. Cena
            price_div = soup.find(id="product_price")
            price = float(price_div['data-price']) if (price_div and 'data-price' in price_div.attrs) else 0.0
            
            # 4. Zdjęcie
            img_tag = soup.find('meta', property='og:image')
            image = img_tag['content'] if img_tag else ""
            
            # 5. Specyfikacja (budowanie słownika)
            specs = {}
            for row in soup.select('.specification__row'):
                n = row.select_one('.specification__name')
                v = row.select_one('.specification__value')
                if n and v:
                    # Dla socketów Morele często używa wielu <span>, zbieramy je
                    items = [item.text.strip() for item in v.select('.specification__item')]
                    if items:
                        specs[n.text.strip()] = ", ".join(items)
                    else:
                        specs[n.text.strip()] = v.text.strip()

            def get_int(txt):
                if not txt: return 0
                m = re.search(r'\d+', txt)
                return int(m.group()) if m else 0

            # --- LOGIKA CHŁODZENIA ---

            # A. Typ chłodzenia
            # Wykrywamy po nazwie lub obecności "Rozmiar chłodnicy" w specyfikacji
            cooling_type = "AIR"
            name_upper = formatted_name.upper()
            if "LIQUID" in name_upper or "AIO" in name_upper or "WODNE" in name_upper or "Rozmiar chłodnicy" in specs:
                cooling_type = "AIO"

            # B. Wysokość (mm)
            # Dla AIR: kluczowe. Dla AIO: mniej ważne (blok pompy jest niski), ale pobieramy jeśli jest.
            height_mm = get_int(specs.get("Wysokość [mm]", "0"))
            
            # Jeśli to AIO i nie ma wysokości, ustawiamy bezpieczną wartość dla bloku (np. 60mm)
            # żeby nie blokowało konfiguratora, który sprawdza max_cpu_cooler_height w obudowie.
            if cooling_type == "AIO" and height_mm == 0:
                height_mm = 65 

            # C. Sockety
            supported_sockets = specs.get("Socket procesora", "")
            # Czyścimy formatowanie
            supported_sockets = re.sub(r'\s+', ' ', supported_sockets).strip()

            # D. TDP i Wentylator
            max_tdp = get_int(specs.get("Maksymalne TDP", "0"))
            fan_size_mm = get_int(specs.get("Średnica wentylatora", "120"))

            return {
                "name": formatted_name,
                "manufacturer": manufacturer,
                "price": price,
                "image": image,
                "shop_url": url,
                "cooling_type": cooling_type,
                "height_mm": height_mm,
                "supported_sockets": supported_sockets,
                "max_tdp": max_tdp,
                "fan_size_mm": fan_size_mm
            }
        except Exception:
            return None