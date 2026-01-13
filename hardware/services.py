from .models import CPU, Motherboard, RAM, GPU, Case, PowerSupply, CPUCooler, Storage
import re

class PCBuilderValidator:
    def __init__(self, build_ids):
        self.build_ids = build_ids
        self.errors = []
        self.warnings = []
        
        # Pobieranie obiektów z bazy (bezpiecznie, jeśli ID nie jest podane)
        self.cpu = CPU.objects.get(pk=build_ids['cpu']) if build_ids.get('cpu') else None
        self.motherboard = Motherboard.objects.get(pk=build_ids['motherboard']) if build_ids.get('motherboard') else None
        self.ram = RAM.objects.get(pk=build_ids['ram']) if build_ids.get('ram') else None
        self.gpu = GPU.objects.get(pk=build_ids['gpu']) if build_ids.get('gpu') else None
        self.storage = Storage.objects.get(pk=build_ids['storage']) if build_ids.get('storage') else None
        self.psu = PowerSupply.objects.get(pk=build_ids['power_supply']) if build_ids.get('power_supply') else None
        self.case = Case.objects.get(pk=build_ids['case']) if build_ids.get('case') else None
        self.cooler = CPUCooler.objects.get(pk=build_ids['cooler']) if build_ids.get('cooler') else None

    def validate(self):
        self.errors = []
        self.warnings = []

        # --- LISTA SPRAWDZEŃ ---
        self._check_cpu_motherboard_socket()
        self._check_motherboard_ram()
        self._check_case_gpu_length()
        self._check_case_cooler_height()
        self._check_case_motherboard_format()
        self._check_cooler_socket()
        self._check_psu_wattage()
        
        # Nowe funkcje:
        self._check_missing_gpu()
        self._check_storage_m2()

        return {
            'is_valid': len(self.errors) == 0,
            'errors': self.errors,
            'warnings': self.warnings
        }

    # --- KONKRETNE METODY SPRAWDZAJĄCE ---

    def _check_cpu_motherboard_socket(self):
        if self.cpu and self.motherboard:
            # Normalizacja: Wielkie litery, usuwamy "SOCKET", "LGA" i spacje
            # Dzięki temu "LGA1700" zamieni się w "1700", a "Socket 1700" też w "1700"
            cpu_socket = self.cpu.socket.upper().replace('SOCKET', '').replace('LGA', '').replace(' ', '').strip()
            mobo_socket = self.motherboard.socket.upper().replace('SOCKET', '').replace('LGA', '').replace(' ', '').strip()
            
            if cpu_socket != mobo_socket:
                self.errors.append(f"Niepasujący socket! Procesor wymaga {self.cpu.socket}, a płyta ma {self.motherboard.socket}.")

    def _check_motherboard_ram(self):
        if self.motherboard and self.ram:
            if self.motherboard.ram_type != self.ram.ram_type:
                self.errors.append(f"Zły typ pamięci RAM! Płyta obsługuje {self.motherboard.ram_type}, a wybrałeś {self.ram.ram_type}.")

    def _check_case_gpu_length(self):
        if self.case and self.gpu:
            if self.gpu.length_mm > self.case.max_gpu_length:
                diff = self.gpu.length_mm - self.case.max_gpu_length
                self.errors.append(f"Karta graficzna jest za długa do tej obudowy o {diff} mm!")

    def _check_case_cooler_height(self):
        if self.case and self.cooler:
            # Dla AIO (wodne) wysokość bloku jest zazwyczaj niska, problem dotyczy chłodzeń powietrznych
            if self.cooler.cooling_type != 'AIO':
                if self.cooler.height_mm > self.case.max_cpu_cooler_height:
                    diff = self.cooler.height_mm - self.case.max_cpu_cooler_height
                    self.errors.append(f"Chłodzenie procesora jest za wysokie o {diff} mm i nie zamkniesz obudowy!")

    def _check_case_motherboard_format(self):
        if self.case and self.motherboard:
            mobo_fmt = self.motherboard.form_factor.lower() # np. 'matx'
            case_compat = self.case.motherboard_compatibility.lower() # np. 'atx, micro atx...'

            # Prosta logika sprawdzania kompatybilności
            is_compatible = False
            
            # Jeśli płyta to ATX, a obudowa ma w opisie "ATX" (ale nie tylko "Micro ATX")
            if mobo_fmt == 'atx' and re.search(r'\batx\b', case_compat): 
                is_compatible = True
            elif 'micro' in mobo_fmt or 'matx' in mobo_fmt:
                if 'micro' in case_compat or 'matx' in case_compat or 'uatx' in case_compat:
                    is_compatible = True
            elif 'itx' in mobo_fmt:
                if 'itx' in case_compat:
                    is_compatible = True
            
            # Fallback
            if mobo_fmt in case_compat:
                is_compatible = True

            if not is_compatible:
                self.errors.append(f"Płyta główna ({self.motherboard.form_factor}) może nie pasować do obudowy.")

    def _check_cooler_socket(self):
        if self.cpu and self.cooler:
            if not self.cooler.supported_sockets:
                return

            cpu_socket = self.cpu.socket.replace('Socket ', '').strip().upper()
            # Sprawdzamy czy socket CPU znajduje się w liście socketów chłodzenia
            if cpu_socket not in self.cooler.supported_sockets.upper():
                # --- USUNIĘTO OSTRZEŻENIE ---
                # self.warnings.append(f"Upewnij się, że chłodzenie wspiera socket {self.cpu.socket}.")
                pass
    def _check_psu_wattage(self):
        if self.psu:
            total_tdp = 0
            if self.cpu: total_tdp += self.cpu.tdp
            if self.gpu: total_tdp += self.gpu.tdp
            
            # Narzut 50W na resztę
            system_load = total_tdp + 50
            
            if self.psu.power_watts < system_load:
                self.errors.append(f"Zasilacz jest za słaby! Zestaw pobiera ok. {system_load}W, a zasilacz ma {self.psu.power_watts}W.")

    def _check_missing_gpu(self):
        if self.cpu and not self.gpu:
            name = self.cpu.name.upper()
            # Sprawdzamy czy to procesor z serii F (Intel) lub bez grafiki
            if ("INTEL" in self.cpu.manufacturer.upper() and ("F" in name and "KF" in name or name.endswith("F"))) or \
               ("RYZEN" in name and "F" in name): # Uproszczone dla Ryzena 7500F
                 if name.endswith("F") or "KF" in name:
                    self.warnings.append(f"⚠️ Procesor {self.cpu.name} nie posiada zintegrowanej karty graficznej. Pamiętaj, aby dodać dedykowaną kartę graficzną!")

    def _check_storage_m2(self):
        if self.motherboard and self.storage:
            # Sprawdzamy czy dysk to NVMe/M.2
            is_nvme = 'NVMe' in self.storage.storage_type or 'M.2' in self.storage.name
            
            # Bezpieczne sprawdzenie czy płyta ma atrybut m2_slots (na wypadek gdyby migracja nie przeszła)
            m2_available = getattr(self.motherboard, 'm2_slots', 0)

            if is_nvme and m2_available == 0:
                self.errors.append(
                    f"❌ Niekompatybilność! Wybrałeś dysk M.2 ({self.storage.name}), "
                    f"ale płyta główna {self.motherboard.name} nie posiada złączy M.2 (według naszej bazy)."
                )