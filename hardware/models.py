from django.db import models

# --- 1. ABSTRACT BASE CLASS (Wzorzec) ---
class Component(models.Model):
    name = models.CharField(max_length=200, verbose_name="Nazwa")
    manufacturer = models.CharField(max_length=100, verbose_name="Producent")
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Cena (PLN)")
    image = models.URLField(blank=True, verbose_name="Link do zdjęcia")
    shop_url = models.URLField(blank=True, null=True, verbose_name="Link do produktu w sklepie")
    last_price_update = models.DateTimeField(null=True, blank=True, verbose_name="Data ost. aktualizacji")
    
    def __str__(self):
        return f"{self.name} ({self.price} PLN)"

    class Meta:
        abstract = True

# --- 2. KONKRETNE PODZESPOŁY (Baza Danych Części) ---

class CPU(Component):
    socket = models.CharField(max_length=50, help_text="np. LGA1700, AM5")
    cores = models.IntegerField(verbose_name="Liczba rdzeni")
    clock_speed = models.FloatField(verbose_name="Taktowanie (GHz)")
    tdp = models.IntegerField(verbose_name="TDP (W)", help_text="Pobór mocy")
    # To pole jest kluczowe dla paska wydajności!
    single_thread_score = models.IntegerField(default=0, verbose_name="PassMark Single Thread")
    
    class Meta:
        verbose_name = "Procesor"
        verbose_name_plural = "Procesory"

# hardware/models.py

# ... (reszta kodu)

class Motherboard(Component):
    socket = models.CharField(max_length=50, help_text="Musi pasować do CPU")
    chipset = models.CharField(max_length=50, help_text="np. Z790, B650")
    
    RAM_TYPE_CHOICES = [('DDR4', 'DDR4'), ('DDR5', 'DDR5')]
    ram_type = models.CharField(max_length=10, choices=RAM_TYPE_CHOICES, verbose_name="Typ RAM")
    
    FORM_FACTOR_CHOICES = [('ATX', 'ATX'), ('mATX', 'mATX'), ('ITX', 'ITX')]
    form_factor = models.CharField(max_length=20, choices=FORM_FACTOR_CHOICES, verbose_name="Format")

    ram_slots = models.IntegerField(default=4, verbose_name="Liczba slotów RAM") 
    
    # --- NOWE POLE (DODAJ TO): ---
    m2_slots = models.IntegerField(default=0, verbose_name="Liczba slotów M.2")

    class Meta:
        verbose_name = "Płyta Główna"
        verbose_name_plural = "Płyty Główne"
class RAM(Component):
    RAM_TYPE_CHOICES = [('DDR4', 'DDR4'), ('DDR5', 'DDR5')]
    ram_type = models.CharField(max_length=10, choices=RAM_TYPE_CHOICES, verbose_name="Typ")
    capacity_gb = models.IntegerField(verbose_name="Pojemność (GB)")
    frequency = models.IntegerField(verbose_name="Taktowanie (MHz)")

    # --- NOWE POLE ---
    modules_count = models.IntegerField(default=1, verbose_name="Liczba modułów")

    class Meta:
        verbose_name = "Pamięć RAM"
        verbose_name_plural = "Pamięci RAM"

# ... (reszta kodu)
class GPU(Component):
    vram_gb = models.IntegerField(verbose_name="Pamięć VRAM (GB)")
    length_mm = models.IntegerField(verbose_name="Długość (mm)")
    tdp = models.IntegerField(default=200, verbose_name="TDP (W)", help_text="Pobór mocy")
    # To pole jest kluczowe dla paska wydajności!
    g3d_mark = models.IntegerField(default=0, verbose_name="PassMark G3D Mark")
    
    class Meta:
        verbose_name = "Karta Graficzna"
        verbose_name_plural = "Karty Graficzne"

class Storage(Component):
    TYPE_CHOICES = [('HDD', 'HDD'), ('SSD SATA', 'SSD SATA'), ('SSD NVMe', 'SSD NVMe')]
    storage_type = models.CharField(max_length=20, choices=TYPE_CHOICES, verbose_name="Typ dysku")
    capacity_gb = models.IntegerField(verbose_name="Pojemność (GB)")
    
    class Meta:
        verbose_name = "Dysk"
        verbose_name_plural = "Dyski"

class PowerSupply(Component):
    STANDARD_CHOICES = [
        ('ATX', 'ATX'),
        ('SFX', 'SFX'),
        ('TFX', 'TFX'),
    ]
    
    power_watts = models.IntegerField(verbose_name="Moc (W)")
    efficiency_rating = models.CharField(max_length=50, verbose_name="Certyfikat", blank=True, help_text="np. 80 Plus Gold")
    standard = models.CharField(max_length=10, choices=STANDARD_CHOICES, default='ATX', verbose_name="Standard")
    
    # Opcjonalnie: czy modularny (przydatne dla użytkownika)
    is_modular = models.BooleanField(default=False, verbose_name="Modularny")

    class Meta:
        verbose_name = "Zasilacz"
        verbose_name_plural = "Zasilacze"# hardware/models.py

# ... (inne modele)

# hardware/models.py

# ... (inne modele)

# hardware/models.py

class Case(Component):
    # Dodałem default='Midi Tower'
    case_type = models.CharField(
        max_length=50, 
        verbose_name="Typ", 
        help_text="np. Midi Tower",
        default="Midi Tower" 
    )
    
    # Dodałem default='ATX'
    motherboard_compatibility = models.CharField(
        max_length=200, 
        verbose_name="Kompatybilność płyt",
        default="ATX"
    )
    
    # Dodałem default=300 (30 cm to bezpieczny standard)
    max_gpu_length = models.IntegerField(
        verbose_name="Max dł. GPU (mm)", 
        help_text="Maksymalna długość karty graficznej",
        default=300 
    )
    
    # Dodałem default=160 (16 cm to standard dla chłodzeń)
    max_cpu_cooler_height = models.IntegerField(
        verbose_name="Max wys. CPU (mm)", 
        help_text="Maksymalna wysokość chłodzenia",
        default=160 
    )

    class Meta:
        verbose_name = "Obudowa"
        verbose_name_plural = "Obudowy"
class CPUCooler(Component):
    COOLING_TYPE_CHOICES = [
        ('AIR', 'Powietrzne'),
        ('AIO', 'Wodne (AIO)'),
        ('CUSTOM', 'Wodne (Custom)'),
    ]

    cooling_type = models.CharField(max_length=10, choices=COOLING_TYPE_CHOICES, default='AIR', verbose_name="Typ chłodzenia")
    
    # Kluczowe dla kompatybilności z obudową
    height_mm = models.IntegerField(verbose_name="Wysokość (mm)", default=0)
    
    # Kluczowe dla kompatybilności z procesorem/płytą
    supported_sockets = models.TextField(verbose_name="Obsługiwane gniazda", help_text="np. AM4, AM5, LGA1700")
    
    max_tdp = models.IntegerField(verbose_name="Max TDP (W)", null=True, blank=True, help_text="Maksymalna moc procesora jaką ogarnie")
    fan_size_mm = models.IntegerField(verbose_name="Średnica wentylatora", default=120)

    class Meta:
        verbose_name = "Chłodzenie CPU"
        verbose_name_plural = "Chłodzenia CPU"