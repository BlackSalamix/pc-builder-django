import requests
from bs4 import BeautifulSoup
import re
import os
from django.core.management.base import BaseCommand
from hardware.models import Case

class Command(BaseCommand):
    help = 'Importuje obudowy komputerowe z pliku case.txt'

    def handle(self, *args, **kwargs):
        file_path = 'case.txt'
        if not os.path.exists(file_path):
            self.stdout.write(self.style.ERROR("Brak pliku case.txt!"))
            return

        with open(file_path, 'r') as f:
            links = [line.strip() for line in f if line.strip()]

        self.stdout.write(f"--- Przetwarzanie {len(links)} linków do obudów... ---\n")

        for url in links:
            try:
                data = self.scrape_morele_case(url)
                
                if not data:
                    self.stdout.write(self.style.ERROR(f"Pominięto (błąd): {url}"))
                    continue

                # WERYFIKACJA
                self.stdout.write("\n" + "="*60)
                self.stdout.write(f" OBUDOWA:      {data['name']}")
                self.stdout.write("="*60)
                self.stdout.write(f" 1. Typ:        {data['case_type']}")
                self.stdout.write(f" 2. Płyty:      {data['motherboard_compatibility']}")
                self.stdout.write(f" 3. Max GPU:    {data['max_gpu_length']} mm")
                self.stdout.write(f" 4. Max CPU:    {data['max_cpu_cooler_height']} mm")
                self.stdout.write(f" 5. Cena:       {data['price']:.2f} PLN".replace('.', ','))
                self.stdout.write("-" * 60)
                
                user_input = input("Zapisać? [y/N]: ")

                if user_input.lower() == 'y':
                    obj, created = Case.objects.update_or_create(
                        name=data['name'],
                        defaults={
                            'manufacturer': data['manufacturer'],
                            'price': data['price'],
                            'image': data['image'],
                            'shop_url': data['shop_url'],
                            'case_type': data['case_type'],
                            'motherboard_compatibility': data['motherboard_compatibility'],
                            'max_gpu_length': data['max_gpu_length'],
                            'max_cpu_cooler_height': data['max_cpu_cooler_height'],
                        }
                    )
                    action = "UTWORZONO" if created else "ZAKTUALIZOWANO"
                    self.stdout.write(self.style.SUCCESS(f"OK! {action}"))
                else:
                    self.stdout.write(self.style.WARNING("Pominięto."))

            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Błąd przy linku {url}: {e}"))

    def scrape_morele_case(self, url):
        headers = {'User-Agent': 'Mozilla/5.0'}
        try:
            resp = requests.get(url, headers=headers, timeout=10)
            if resp.status_code != 200: return None
            soup = BeautifulSoup(resp.content, 'html.parser')
            
            # 1. Podstawowe dane
            name_tag = soup.find('h1', class_='prod-name')
            raw_name = name_tag.text.strip() if name_tag else "Nieznany"
            
            # Usuwamy "Obudowa " z nazwy
            formatted_name = raw_name.replace("Obudowa ", "").strip()
            
            content_div = soup.find('div', class_='product-content')
            manufacturer = content_div['data-product-brand'] if content_div else "Nieznany"
            
            price_div = soup.find(id="product_price")
            price = float(price_div['data-price']) if (price_div and 'data-price' in price_div.attrs) else 0.0
            
            img_tag = soup.find('meta', property='og:image')
            image = img_tag['content'] if img_tag else ""
            
            # 2. Specyfikacja
            specs = {}
            for row in soup.select('.specification__row'):
                n = row.select_one('.specification__name')
                v = row.select_one('.specification__value')
                if n and v:
                    specs[n.text.strip()] = v.text.strip()

            # --- LOGIKA OBUDOWY ---

            # A. Typ obudowy
            case_type = specs.get("Typ obudowy", "Midi Tower")

            # B. Kompatybilność płyt (czyścimy zbędne spacje i nowe linie)
            raw_mobo = specs.get("Kompatybilność", "ATX")
            # Usuwamy dziwne formatowanie, zostawiamy czysty tekst
            mobo_compat = " ".join(raw_mobo.split()) 

            # C. Max GPU (Długość karty graficznej) - konwersja cm -> mm
            raw_gpu = specs.get("Maksymalna długość karty graficznej [cm]", "0")
            max_gpu = 0
            gpu_match = re.search(r'(\d+(?:[.,]\d+)?)', raw_gpu)
            if gpu_match:
                val = float(gpu_match.group(1).replace(',', '.'))
                max_gpu = int(val * 10) # 31 cm -> 310 mm

            # D. Max CPU (Wysokość chłodzenia) - konwersja cm -> mm
            raw_cpu = specs.get("Maksymalna wysokość układu chłodzenia CPU [cm]", "0")
            max_cpu = 0
            cpu_match = re.search(r'(\d+(?:[.,]\d+)?)', raw_cpu)
            if cpu_match:
                val = float(cpu_match.group(1).replace(',', '.'))
                max_cpu = int(val * 10) # 15.9 cm -> 159 mm

            return {
                "name": formatted_name,
                "manufacturer": manufacturer,
                "price": price,
                "image": image,
                "shop_url": url,
                "case_type": case_type,
                "motherboard_compatibility": mobo_compat,
                "max_gpu_length": max_gpu,
                "max_cpu_cooler_height": max_cpu
            }
        except Exception:
            return None