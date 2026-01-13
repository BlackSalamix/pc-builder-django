import requests
from bs4 import BeautifulSoup
import re
import os
from django.core.management.base import BaseCommand
from hardware.models import CPU 

class Command(BaseCommand):
    help = 'Importuje procesory z pliku cpu.txt z zatwierdzaniem danych'

    def handle(self, *args, **kwargs):
        # 1. BAZA PASSMARK
        self.stdout.write("--- KROK 1: Pobieranie bazy wyników PassMark (Single Thread)... ---")
        benchmark_db = self.get_passmark_scores()
        
        if not benchmark_db:
            self.stdout.write(self.style.ERROR("Nie udało się pobrać benchmarków. Czy masz internet?"))
        else:
            self.stdout.write(self.style.SUCCESS(f"Pobrano wyniki dla {len(benchmark_db)} procesorów."))

        # 2. PLIK Z LINKAMI
        file_path = 'cpu.txt'
        if not os.path.exists(file_path):
            self.stdout.write(self.style.ERROR("Brak pliku cpu.txt w głównym folderze!"))
            return

        with open(file_path, 'r') as f:
            links = [line.strip() for line in f if line.strip()]

        self.stdout.write(f"--- KROK 2: Przetwarzanie {len(links)} linków ze sklepu... ---\n")

        # 3. PĘTLA PO LINKACH
        for url in links:
            try:
                data = self.scrape_morele(url)
                
                if not data:
                    self.stdout.write(self.style.ERROR(f"Pominięto (błąd pobierania ze sklepu): {url}"))
                    continue

                # 4. WYNIK BENCHMARKU - SZUKANIE
                # Klucz: małe litery, bez spacji, bez myślników
                search_key = data['name'].lower().replace(" ", "").replace("-", "")
                
                # Próba 1: Dokładna
                score = benchmark_db.get(search_key, 0)
                
                # Próba 2 (Fallback): Czasem sklep ma "Intel Core i7-14700KF", a benchmark "Intel Core i7 14700KF"
                if score == 0:
                     # Usunięcie myślników z nazwy
                     alt_key = search_key.replace("-", "")
                     score = benchmark_db.get(alt_key, 0)

                # ==========================================
                # Tabela weryfikacyjna dla Ciebie
                # ==========================================
                self.stdout.write("\n" + "="*60)
                self.stdout.write(f" PRODUKT ZE SKLEPU: {data['name']}")
                self.stdout.write("="*60)
                self.stdout.write(f" 1. Producent:   {data['manufacturer']}")
                self.stdout.write(f" 2. Cena:        {data['price']:.2f} PLN".replace('.', ','))
                self.stdout.write(f" 3. Socket:      {data['socket']}")
                self.stdout.write(f" 4. Rdzenie:     {data['cores']}")
                self.stdout.write(f" 5. Taktowanie:  {data['clock_speed']} GHz")
                self.stdout.write(f" 6. TDP:         {data['tdp']} W")
                
                if score > 0:
                    self.stdout.write(self.style.SUCCESS(f" 7. Wynik Score: {score} pkt (Znaleziono w PassMark)"))
                else:
                    self.stdout.write(self.style.WARNING(f" 7. Wynik Score: BRAK (Zostanie wpisane 0)"))
                    self.stdout.write(f"    (Szukano klucza: '{search_key}')")
                
                self.stdout.write("-" * 60)
                
                user_input = input("Czy zapisać ten produkt do bazy? [y/N]: ")

                if user_input.lower() == 'y':
                    obj, created = CPU.objects.update_or_create(
                        name=data['name'],
                        defaults={
                            'manufacturer': data['manufacturer'],
                            'price': data['price'],
                            'image': data['image'],
                            'shop_url': data['shop_url'],
                            'socket': data['socket'],
                            'cores': data['cores'],
                            'clock_speed': data['clock_speed'],
                            'tdp': data['tdp'],
                            'single_thread_score': score
                        }
                    )
                    action = "UTWORZONO" if created else "ZAKTUALIZOWANO"
                    self.stdout.write(self.style.SUCCESS(f"OK! {action}: {data['name']}"))
                else:
                    self.stdout.write(self.style.WARNING("Pominięto."))

            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Krytyczny błąd przy linku {url}: {e}"))

    # --- METODY POMOCNICZE ---

    def get_passmark_scores(self):
        url = "https://www.cpubenchmark.net/singleThread.html"
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
        scores = {}
        
        try:
            resp = requests.get(url, headers=headers, timeout=20)
            soup = BeautifulSoup(resp.content, 'html.parser')
            
            # POPRAWKA: Pobieramy WSZYSTKIE listy (find_all), a nie tylko pierwszą
            all_charts = soup.find_all('ul', class_='chartlist')
            
            total_items = 0
            
            for chart_list in all_charts:
                items = chart_list.find_all('li')
                for item in items:
                    name_tag = item.find('span', class_='prdname')
                    score_tag = item.find('span', class_='count')
                    
                    if name_tag and score_tag:
                        name = name_tag.text.strip()
                        raw_score = score_tag.text.replace(',', '').strip()
                        
                        # Czyszczenie klucza: "Intel Core i7-14700KF @ 3.40GHz" -> "intelcorei714700kf"
                        clean_name = name.split('@')[0].strip() # Usuwa końcówkę z GHz jeśli jest
                        clean_key = clean_name.lower().replace(" ", "").replace("-", "")
                        
                        if raw_score.isdigit():
                            scores[clean_key] = int(raw_score)
                            total_items += 1
            
            print(f"(DEBUG) Przeskanowano list HTML: {len(all_charts)}, Znaleziono procesorów: {total_items}")
                            
        except Exception as e:
            print(f"Błąd PassMark: {e}")
        
        return scores

    def scrape_morele(self, url):
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept-Language': 'pl-PL,pl;q=0.9,en-US;q=0.8,en;q=0.7'
        }
        try:
            resp = requests.get(url, headers=headers, timeout=10)
            if resp.status_code != 200: return None
            soup = BeautifulSoup(resp.content, 'html.parser')
            
            name_tag = soup.find('h1', class_='prod-name')
            raw_name = name_tag.text.strip() if name_tag else "Nieznany"
            formatted_name = raw_name.replace("Procesor ", "").split(',')[0].strip()
            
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
                m = re.search(r'\d+', txt)
                return int(m.group()) if m else 0
            
            def get_float(txt):
                m = re.search(r'\d+\.?\d*', txt)
                return float(m.group()) if m else 0.0
                
            def normalize_socket(sock):
                s = sock.upper()
                if "1700" in s: return "LGA1700"
                if "1200" in s: return "LGA1200"
                if "1151" in s: return "LGA1151"
                if "AM5" in s: return "AM5"
                if "AM4" in s: return "AM4"
                return sock

            return {
                "name": formatted_name,
                "manufacturer": manufacturer,
                "price": price,
                "image": image,
                "shop_url": url,
                "socket": normalize_socket(specs.get("Typ gniazda", "-")),
                "cores": get_int(specs.get("Liczba rdzeni", "0")),
                "clock_speed": get_float(specs.get("Częstotliwość taktowania procesora", "0")),
                "tdp": get_int(specs.get("TDP", "0")),
            }
        except Exception:
            return None