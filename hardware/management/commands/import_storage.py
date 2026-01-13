import requests
from bs4 import BeautifulSoup
import re
import os
from django.core.management.base import BaseCommand
from hardware.models import Storage

class Command(BaseCommand):
    help = 'Importuje dyski SSD (SATA i NVMe) z pliku storage.txt'

    def handle(self, *args, **kwargs):
        file_path = 'storage.txt'
        if not os.path.exists(file_path):
            self.stdout.write(self.style.ERROR("Brak pliku storage.txt!"))
            return

        with open(file_path, 'r') as f:
            links = [line.strip() for line in f if line.strip()]

        self.stdout.write(f"--- Przetwarzanie {len(links)} linków do dysków... ---\n")

        for url in links:
            try:
                data = self.scrape_morele_storage(url)
                
                if not data:
                    self.stdout.write(self.style.ERROR(f"Pominięto (błąd): {url}"))
                    continue

                # WERYFIKACJA
                self.stdout.write("\n" + "="*60)
                self.stdout.write(f" DYSK:         {data['name']}")
                self.stdout.write("="*60)
                self.stdout.write(f" 1. Typ:        {data['storage_type']}")   # Kluczowe rozróżnienie
                self.stdout.write(f" 2. Pojemność:  {data['capacity_gb']} GB")
                self.stdout.write(f" 3. Cena:       {data['price']:.2f} PLN".replace('.', ','))
                self.stdout.write("-" * 60)
                
                user_input = input("Zapisać? [y/N]: ")

                if user_input.lower() == 'y':
                    obj, created = Storage.objects.update_or_create(
                        name=data['name'],
                        defaults={
                            'manufacturer': data['manufacturer'],
                            'price': data['price'],
                            'image': data['image'],
                            'shop_url': data['shop_url'],
                            'storage_type': data['storage_type'],
                            'capacity_gb': data['capacity_gb'],
                        }
                    )
                    action = "UTWORZONO" if created else "ZAKTUALIZOWANO"
                    self.stdout.write(self.style.SUCCESS(f"OK! {action}"))
                else:
                    self.stdout.write(self.style.WARNING("Pominięto."))

            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Błąd przy linku {url}: {e}"))

    def scrape_morele_storage(self, url):
        headers = {'User-Agent': 'Mozilla/5.0'}
        try:
            resp = requests.get(url, headers=headers, timeout=10)
            if resp.status_code != 200: return None
            soup = BeautifulSoup(resp.content, 'html.parser')
            
            # 1. Nazwa
            name_tag = soup.find('h1', class_='prod-name')
            raw_name = name_tag.text.strip() if name_tag else "Nieznany"
            
            # Formatowanie: usuwamy "Dysk SSD " i nawiasy z kodem
            temp_name = raw_name.replace("Dysk SSD ", "").strip()
            formatted_name = re.sub(r'\s*\(.*\)$', '', temp_name)
            
            # 2. Cena
            price_div = soup.find(id="product_price")
            price = 0.0
            if price_div and 'data-price' in price_div.attrs:
                price = float(price_div['data-price'])
                
            # 3. Producent
            content_div = soup.find('div', class_='product-content')
            manufacturer = content_div['data-product-brand'] if content_div else "Nieznany"
            
            # 4. Zdjęcie
            img_tag = soup.find('meta', property='og:image')
            image = img_tag['content'] if img_tag else ""
            
            # 5. Specyfikacja
            specs = {}
            for row in soup.select('.specification__row'):
                n = row.select_one('.specification__name')
                v = row.select_one('.specification__value')
                if n and v:
                    specs[n.text.strip()] = v.text.strip()

            # --- LOGIKA POJEMNOŚCI ---
            raw_cap = specs.get("Pojemność dysku", specs.get("Pojemność", "0"))
            capacity_gb = 0
            
            # Szukamy liczby (np. 1, 2, 512, 1000)
            cap_match = re.search(r'(\d+(?:[.,]\d+)?)', raw_cap)
            if cap_match:
                val = float(cap_match.group(1).replace(',', '.'))
                # Jeśli w nazwie pola jest "TB", mnożymy przez 1024
                if "TB" in raw_cap:
                    capacity_gb = int(val * 1024)
                else:
                    capacity_gb = int(val)

            # --- LOGIKA TYPU (SATA vs NVMe) ---
            raw_interface = specs.get("Interfejs", "").upper()
            
            storage_type = "SSD SATA" # Domyślnie
            
            if "NVME" in raw_interface or "PCI-E" in raw_interface:
                storage_type = "SSD NVMe"
            elif "SATA" in raw_interface:
                storage_type = "SSD SATA"

            return {
                "name": formatted_name,
                "manufacturer": manufacturer,
                "price": price,
                "image": image,
                "shop_url": url,
                "storage_type": storage_type,
                "capacity_gb": capacity_gb
            }
        except Exception:
            return None