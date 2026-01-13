import requests
from bs4 import BeautifulSoup
import time
import random
import re # Dodajemy moduł do wyrażeń regularnych
from django.core.management.base import BaseCommand
from hardware.models import CPU, Motherboard, RAM, GPU, Storage, PowerSupply, Case, CPUCooler

class Command(BaseCommand):
    help = 'Aktualizuje ceny produktów ze sklepu Morele.net'

    def handle(self, *args, **kwargs):
        self.stdout.write("--- Rozpoczynam aktualizację cen... ---")
        
        # Lista modeli do sprawdzenia
        models = [CPU, Motherboard, RAM, GPU, Storage, PowerSupply, Case, CPUCooler]
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept-Language': 'pl-PL,pl;q=0.9,en-US;q=0.8,en;q=0.7'
        }

        for model in models:
            items = model.objects.all()
            for item in items:
                if not item.shop_url:
                    continue

                try:
                    # Opóźnienie, żeby nie dostać bana (0.5 - 1.5 sekundy)
                    time.sleep(random.uniform(0.5, 1.5))
                    
                    resp = requests.get(item.shop_url, headers=headers, timeout=10)
                    
                    if resp.status_code == 404:
                        self.stdout.write(self.style.ERROR(f"BŁĄD SIECI: {item.name} (404 - Produkt nie istnieje)"))
                        continue
                        
                    if resp.status_code != 200:
                        self.stdout.write(self.style.ERROR(f"BŁĄD SIECI: {item.name} (Kod: {resp.status_code})"))
                        continue

                    soup = BeautifulSoup(resp.content, 'html.parser')
                    
                    # --- LOGIKA CENY ---
                    price = 0.0
                    
                    # 1. Próba: atrybut 'data-price' (najbezpieczniejsza)
                    price_div = soup.find(id="product_price")
                    if price_div and 'data-price' in price_div.attrs:
                        price = float(price_div['data-price'])
                    
                    # 2. Próba: szukanie w treści, jeśli metoda 1 zawiodła
                    else:
                        price_box = soup.find('div', class_='product-price')
                        if price_box:
                            raw_text = price_box.text.strip()
                            price = self.clean_price(raw_text)

                    if price > 0:
                        item.price = price
                        item.save()
                        self.stdout.write(self.style.SUCCESS(f"OK: {item.name} -> {price} PLN"))
                    else:
                        self.stdout.write(self.style.WARNING(f"BŁĄD PARSOWANIA: {item.name} (Cena 0.0)"))

                except Exception as e:
                    self.stdout.write(self.style.ERROR(f"WYJĄTEK: {item.name} - {e}"))

        self.stdout.write("--- Zakończono ---")

    def clean_price(self, text):
        """
        Czyści tekst ceny. Zamienia '1979\n(1979/1szt.)' na 1979.0.
        """
        try:
            # 1. Usuwamy wszystko co nie jest cyfrą, przecinkiem lub kropką
            # Ale uwaga: czasem jest spacja jako separator tysięcy (1 999)
            
            # Bierzemy tylko pierwszą linię (rozwiązuje problem z '1979/1szt' w nowej linii)
            text = text.split('\n')[0]
            
            # Szukamy wzorca liczby (np. 1234, 1234.99, 1 234,99)
            # Regex szuka cyfr, opcjonalnie spacji, potem przecinka/kropki i groszy
            match = re.search(r'[\d\s]+[.,]?\d*', text)
            
            if match:
                clean_str = match.group(0)
                # Zamieniamy przecinek na kropkę i usuwamy spacje
                clean_str = clean_str.replace(',', '.').replace(' ', '').strip()
                return float(clean_str)
            return 0.0
        except:
            return 0.0