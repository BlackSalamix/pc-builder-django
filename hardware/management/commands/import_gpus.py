import requests
from bs4 import BeautifulSoup
import re
import os
import difflib
from django.core.management.base import BaseCommand
from hardware.models import GPU 

class Command(BaseCommand):
    help = 'Importuje GPU (z naprawionym pobieraniem benchmarków)'

    def handle(self, *args, **kwargs):
        # 1. POBIERANIE WYNIKÓW PASSMARK
        self.stdout.write("--- KROK 1: Pobieranie bazy wyników GPU PassMark... ---")
        benchmark_db = self.get_passmark_gpu_scores()
        
        if not benchmark_db:
            self.stdout.write(self.style.ERROR("BŁĄD: Pusta baza benchmarków! Prawdopodobnie ban IP lub błąd 403."))
            # Jeśli nie ma bazy, nie ma sensu iść dalej, bo wpiszesz same zera
            return
        else:
            self.stdout.write(self.style.SUCCESS(f"Załadowano {len(benchmark_db)} wyników benchmarków."))

        # 2. PLIK Z LINKAMI
        file_path = 'gpu.txt'
        if not os.path.exists(file_path):
            self.stdout.write(self.style.ERROR("Brak pliku gpu.txt!"))
            return

        with open(file_path, 'r') as f:
            links = [line.strip() for line in f if line.strip()]

        self.stdout.write(f"--- KROK 2: Przetwarzanie {len(links)} linków... ---\n")

        # 3. GŁÓWNA PĘTLA
        for url in links:
            try:
                data = self.scrape_morele_gpu(url)
                
                if not data:
                    self.stdout.write(self.style.ERROR(f"Pominięto (błąd pobierania ze sklepu): {url}"))
                    continue

                # 4. LOGIKA DOPASOWANIA
                raw_chip = data['chipset'].lower()
                clean_chip = raw_chip.replace("amd", "").replace("nvidia", "").replace("geforce", "").replace("radeon", "").replace(" ", "").replace("-", "")
                
                search_keys = [
                    f"radeon{clean_chip}",
                    f"geforce{clean_chip}",
                    f"radeon{clean_chip}{int(data['vram'])}gb",
                    f"geforce{clean_chip}{int(data['vram'])}gb",
                    clean_chip
                ]

                score = 0
                match_info = ""

                for key in search_keys:
                    if key in benchmark_db:
                        score = benchmark_db[key]
                        match_info = key
                        break
                
                # Diagnostyka
                similar_keys = []
                if score == 0:
                    similar_keys = difflib.get_close_matches(search_keys[0], benchmark_db.keys(), n=3, cutoff=0.6)

                # ==========================================
                # WERYFIKACJA
                # ==========================================
                self.stdout.write("\n" + "="*60)
                self.stdout.write(f" KARTA: {data['name']}")
                self.stdout.write("="*60)
                self.stdout.write(f" 1. Producent:   {data['manufacturer']}")
                self.stdout.write(f" 2. Cena:        {data['price']:.2f} PLN".replace('.', ','))
                self.stdout.write(f" 3. Chipset:     {data['chipset']}")
                self.stdout.write(f" 4. VRAM:        {data['vram']} GB")
                
                if score > 0:
                    self.stdout.write(self.style.SUCCESS(f" 5. Wynik:       {score} pkt (Znaleziono: '{match_info}')"))
                else:
                    self.stdout.write(self.style.WARNING(f" 5. Wynik:       BRAK! (Score=0)"))
                    # self.stdout.write(f"    (Debug: szukano {search_keys})")
                
                self.stdout.write("-" * 60)
                
                user_input = input("Czy zapisać? [y/N]: ")

                if user_input.lower() == 'y':
                    obj, created = GPU.objects.update_or_create(
                        name=data['name'],
                        defaults={
                            'manufacturer': data['manufacturer'],
                            'price': data['price'],
                            'image': data['image'],
                            'shop_url': data['shop_url'],
                            'vram_gb': data['vram'],
                            'length_mm': data['length'],
                            'g3d_mark': score,
                            'tdp': 200
                        }
                    )
                    action = "UTWORZONO" if created else "ZAKTUALIZOWANO"
                    self.stdout.write(self.style.SUCCESS(f"OK! {action}"))
                else:
                    self.stdout.write(self.style.WARNING("Pominięto."))

            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Błąd przy linku {url}: {e}"))

    # --- METODY POMOCNICZE ---

    def get_passmark_gpu_scores(self):
        url = "https://www.videocardbenchmark.net/high_end_gpus.html"
        # TU BYŁ PROBLEM - teraz udajemy pełną przeglądarkę Chrome na Windows 10
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
            'Referer': 'https://www.videocardbenchmark.net/'
        }
        scores = {}
        
        try:
            print("   -> Łączenie z bazą PassMark...")
            resp = requests.get(url, headers=headers, timeout=20)
            
            if resp.status_code != 200:
                print(f"   -> BŁĄD HTTP: {resp.status_code}")
                return {}

            soup = BeautifulSoup(resp.content, 'html.parser')
            all_charts = soup.find_all('ul', class_='chartlist')
            
            count = 0
            for chart_list in all_charts:
                items = chart_list.find_all('li')
                for item in items:
                    name_tag = item.find('span', class_='prdname')
                    score_tag = item.find('span', class_='count')
                    
                    if name_tag and score_tag:
                        name = name_tag.text.strip()
                        raw_score = score_tag.text.replace(',', '').strip()
                        clean_key = name.lower().replace(" ", "").replace("-", "")
                        
                        if raw_score.isdigit():
                            scores[clean_key] = int(raw_score)
                            count += 1
            print(f"   -> Pobrano {count} wpisów.")
                            
        except Exception as e:
            print(f"   -> Wyjątek połączenia: {e}")
        
        return scores

    def scrape_morele_gpu(self, url):
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept-Language': 'pl-PL,pl;q=0.9'
        }
        try:
            resp = requests.get(url, headers=headers, timeout=10)
            if resp.status_code != 200: return None
            soup = BeautifulSoup(resp.content, 'html.parser')
            
            name_tag = soup.find('h1', class_='prod-name')
            raw_name = name_tag.text.strip() if name_tag else "Nieznany"
            
            # Formatowanie nazwy (ucinanie nawiasów)
            temp_name = raw_name.replace("Karta graficzna ", "").strip()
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
            
            chipset = specs.get("Rodzaj chipsetu", specs.get("Chipset", "Nieznany"))
            
            vram_raw = specs.get("Ilość pamięci RAM", "0")
            vram_val = get_int(vram_raw)
            if "MB" in vram_raw and vram_val > 1000:
                vram_val = int(vram_val / 1024)
            
            length_raw = specs.get("Długość karty", "0")
            length_val = get_int(length_raw)

            return {
                "name": formatted_name,
                "manufacturer": manufacturer,
                "price": price,
                "image": image,
                "shop_url": url,
                "chipset": chipset,
                "vram": vram_val,
                "length": length_val
            }
        except Exception:
            return None