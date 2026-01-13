import requests
from bs4 import BeautifulSoup
import re
import os
from django.core.management.base import BaseCommand
from hardware.models import RAM

class Command(BaseCommand):
    help = 'Importuje RAM (z liczbą modułów)'

    def handle(self, *args, **kwargs):
        file_path = 'ram.txt'
        if not os.path.exists(file_path):
            self.stdout.write(self.style.ERROR("Brak pliku ram.txt!"))
            return

        with open(file_path, 'r') as f:
            links = [line.strip() for line in f if line.strip()]

        self.stdout.write(f"--- Przetwarzanie {len(links)} linków... ---\n")

        for url in links:
            try:
                data = self.scrape_morele_ram(url)
                
                if not data:
                    self.stdout.write(self.style.ERROR(f"Pominięto (błąd): {url}"))
                    continue

                # WERYFIKACJA
                self.stdout.write("\n" + "="*60)
                self.stdout.write(f" PAMIĘĆ RAM: {data['name']}")
                self.stdout.write("="*60)
                self.stdout.write(f" 1. Cena:       {data['price']:.2f} PLN".replace('.', ','))
                self.stdout.write(f" 2. Typ:        {data['ram_type']}")
                self.stdout.write(f" 3. Pojemność:  {data['capacity_gb']} GB")
                self.stdout.write(f" 4. Moduły:     {data['modules_count']} szt.") # <-- Nowe
                self.stdout.write(f" 5. Taktowanie: {data['frequency']} MHz")
                self.stdout.write("-" * 60)
                
                user_input = input("Zapisać? [y/N]: ")

                if user_input.lower() == 'y':
                    obj, created = RAM.objects.update_or_create(
                        name=data['name'],
                        defaults={
                            'manufacturer': data['manufacturer'],
                            'price': data['price'],
                            'image': data['image'],
                            'shop_url': data['shop_url'],
                            'ram_type': data['ram_type'],
                            'capacity_gb': data['capacity_gb'],
                            'frequency': data['frequency'],
                            'modules_count': data['modules_count'] # <-- Zapisujemy nowe pole
                        }
                    )
                    action = "UTWORZONO" if created else "ZAKTUALIZOWANO"
                    self.stdout.write(self.style.SUCCESS(f"OK! {action}"))
                else:
                    self.stdout.write(self.style.WARNING("Pominięto."))

            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Błąd przy linku {url}: {e}"))

    def scrape_morele_ram(self, url):
        headers = {'User-Agent': 'Mozilla/5.0'}
        try:
            resp = requests.get(url, headers=headers, timeout=10)
            if resp.status_code != 200: return None
            soup = BeautifulSoup(resp.content, 'html.parser')
            
            name_tag = soup.find('h1', class_='prod-name')
            raw_name = name_tag.text.strip() if name_tag else "Nieznany"
            
            # Formatowanie nazwy (ucinanie nawiasów i "Pamięć")
            temp_name = raw_name.replace("Pamięć ", "").strip()
            formatted_name = re.sub(r'\s*\(.*\)$', '', temp_name)
            
            price_div = soup.find(id="product_price")
            price = 0.0
            if price_div and 'data-price' in price_div.attrs:
                price = float(price_div['data-price'])
                
            content_div = soup.find('div', class_='product-content')
            manufacturer = content_div['data-product-brand'] if content_div else "Nieznany"
            
            img_tag = soup.find('meta', property='og:image')
            image = img_tag['content'] if img_tag else ""
            
            specs = {}
            for row in soup.select('.specification__row'):
                n = row.select_one('.specification__name')
                v = row.select_one('.specification__value')
                if n and v:
                    specs[n.text.strip()] = v.text.strip()
                    
            def get_int(txt):
                if not txt: return 0
                m = re.search(r'\d+', txt)
                return int(m.group()) if m else 0

            raw_type = specs.get("Typ pamięci", specs.get("Standard pamięci", "DDR5"))
            ram_type = "DDR5" if "DDR5" in raw_type else "DDR4"

            raw_cap = specs.get("Pojemność łączna", specs.get("Pojemność", "0"))
            capacity_gb = get_int(raw_cap)
            
            # Liczba modułów (Nowe)
            raw_mods = specs.get("Liczba modułów", "1")
            modules_count = get_int(raw_mods)
            
            raw_freq = specs.get("Częstotliwość pracy [MHz]", specs.get("Taktowanie pamięci", "0"))
            frequency = get_int(raw_freq)

            return {
                "name": formatted_name,
                "manufacturer": manufacturer,
                "price": price,
                "image": image,
                "shop_url": url,
                "ram_type": ram_type,
                "capacity_gb": capacity_gb,
                "frequency": frequency,
                "modules_count": modules_count
            }
        except Exception:
            return None