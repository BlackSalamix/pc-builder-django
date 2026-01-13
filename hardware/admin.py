from django.contrib import admin
from .models import CPU, Motherboard, RAM, GPU, Storage, PowerSupply, Case, CPUCooler

# Rejestracja modeli w panelu admina
admin.site.register(CPU)
admin.site.register(Motherboard)
admin.site.register(RAM)
admin.site.register(GPU)
admin.site.register(Storage)
admin.site.register(PowerSupply)
admin.site.register(Case)
admin.site.register(CPUCooler)

# USUNIĘTO: admin.site.register(PCBuild)