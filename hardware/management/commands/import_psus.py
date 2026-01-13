import requests
from bs4 import BeautifulSoup
import re
import os
from django.core.management.base import BaseCommand
from hardware.models import PowerSupply

class Command(BaseCommand):
    help = 'Importuje zasilacze (PSU) z pliku psu.txt'

    def handle(self, *args, **kwargs):
        file_path = 'psu.txt'
        if not os.path.exists(file_path):
            self.stdout.write(self.style.ERROR("Brak pliku psu.txt!"))
            return

        with open(file_path, 'r') as f:
            links = [line.strip() for line in f if line.strip()]

        self.stdout.write(f"--- Przetwarzanie {len(links)} linków do zasilaczy... ---\n")

        for url in links:
            try:
                data = self.scrape_morele_psu(url)
                
                if not data:
                    self.stdout.write(self.style.ERROR(f"Pominięto (błąd): {url}"))
                    continue

                # WERYFIKACJA
                self.stdout.write("\n" + "="*60)
                self.stdout.write(f" ZASILACZ:     {data['name']}")
                self.stdout.write("="*60)
                self.stdout.write(f" 1. Producent:  {data['manufacturer']}")
                self.stdout.write(f" 2. Cena:       {data['price']:.2f} PLN".replace('.', ','))
                self.stdout.write(f" 3. Moc:        {data['power_watts']} W")
                self.stdout.write(f" 4. Certyfikat: {data['efficiency_rating']}")
                self.stdout.write(f" 5. Standard:   {data['standard']}")
                self.stdout.write(f" 6. Modularny:  {'Tak' if data['is_modular'] else 'Nie'}")
                self.stdout.write("-" * 60)
                
                user_input = input("Zapisać? [y/N]: ")

                if user_input.lower() == 'y':
                    obj, created = PowerSupply.objects.update_or_create(
                        name=data['name'],
                        defaults={
                            'manufacturer': data['manufacturer'],
                            'price': data['price'],
                            'image': data['image'],
                            'shop_url': data['shop_url'],
                            'power_watts': data['power_watts'],
                            'efficiency_rating': data['efficiency_rating'],
                            'standard': data['standard'],
                            'is_modular': data['is_modular'],
                        }
                    )
                    action = "UTWORZONO" if created else "ZAKTUALIZOWANO"
                    self.stdout.write(self.style.SUCCESS(f"OK! {action}"))
                else:
                    self.stdout.write(self.style.WARNING("Pominięto."))

            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Błąd przy linku {url}: {e}"))

    def scrape_morele_psu(self, url):
        headers = {'User-Agent': 'Mozilla/5.0'}
        try:
            resp = requests.get(url, headers=headers, timeout=10)
            if resp.status_code != 200: return None
            soup = BeautifulSoup(resp.content, 'html.parser')
            
            # 1. Nazwa i Producent
            name_tag = soup.find('h1', class_='prod-name')
            raw_name = name_tag.text.strip() if name_tag else "Nieznany"
            
            # Czyszczenie nazwy: usuwamy "Zasilacz " i kod w nawiasie
            temp_name = raw_name.replace("Zasilacz ", "").strip()
            formatted_name = re.sub(r'\s*\(.*\)$', '', temp_name)
            
            content_div = soup.find('div', class_='product-content')
            manufacturer = content_div['data-product-brand'] if content_div else "Nieznany"
            
            # 2. Cena i Obrazek
            price_div = soup.find(id="product_price")
            price = float(price_div['data-price']) if (price_div and 'data-price' in price_div.attrs) else 0.0
            
            img_tag = soup.find('meta', property='og:image')
            image = img_tag['content'] if img_tag else ""
            
            # 3. Specyfikacja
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

            # A. Moc (np. "650W" -> 650)
            raw_power = specs.get("Moc", "0")
            power_watts = get_int(raw_power)

            # B. Certyfikat (np. "80 Plus Bronze")
            efficiency_rating = specs.get("Certyfikat sprawności", "Brak")

            # C. Standard (ATX / SFX)
            raw_standard = specs.get("Standard/Format", "ATX").upper()
            standard = "ATX"
            if "SFX" in raw_standard:
                standard = "SFX"
            elif "TFX" in raw_standard:
                standard = "TFX"
            
            # D. Modularność
            raw_modular = specs.get("Modularne okablowanie", "Nie")
            # Jeśli jest "W pełni modularne" lub "Częściowo" to True
            is_modular = "Nie" not in raw_modular and "Brak" not in raw_modular

            return {
                "name": formatted_name,
                "manufacturer": manufacturer,
                "price": price,
                "image": image,
                "shop_url": url,
                "power_watts": power_watts,
                "efficiency_rating": efficiency_rating,
                "standard": standard,
                "is_modular": is_modular
            }
        except Exception:
            return None