from django.shortcuts import render
from django.http import FileResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
import json
import io
import os
import datetime

# ReportLab imports
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# DRF imports
from rest_framework import generics
from rest_framework.views import APIView
from rest_framework.response import Response

# Twoje Importy
from .models import CPU, Motherboard, RAM, GPU, Storage, PowerSupply, Case, CPUCooler
from .serializers import (
    CPUSerializer, MotherboardSerializer, RAMSerializer, GPUSerializer, 
    StorageSerializer, PowerSupplySerializer, CaseSerializer, CPUCoolerSerializer
)
from .services import PCBuilderValidator  # <--- WAŻNE: Import walidatora

# --- WIDOKI API (Listowanie) ---
class CPUListAPI(generics.ListAPIView):
    queryset = CPU.objects.all()
    serializer_class = CPUSerializer

class MotherboardListAPI(generics.ListAPIView):
    queryset = Motherboard.objects.all()
    serializer_class = MotherboardSerializer

class RAMListAPI(generics.ListAPIView):
    queryset = RAM.objects.all()
    serializer_class = RAMSerializer

class GPUListAPI(generics.ListAPIView):
    queryset = GPU.objects.all()
    serializer_class = GPUSerializer

class StorageListAPI(generics.ListAPIView):
    queryset = Storage.objects.all()
    serializer_class = StorageSerializer

class PowerSupplyListAPI(generics.ListAPIView):
    queryset = PowerSupply.objects.all()
    serializer_class = PowerSupplySerializer

class CaseListAPI(generics.ListAPIView):
    queryset = Case.objects.all()
    serializer_class = CaseSerializer

class CPUCoolerListAPI(generics.ListAPIView):
    queryset = CPUCooler.objects.all()
    serializer_class = CPUCoolerSerializer

# --- API WALIDACJI (MÓZG SYSTEMU) ---
class ValidateBuildAPI(APIView):
    """
    Przyjmuje JSON z ID części, np:
    { "cpu": 1, "motherboard": 5, ... }
    """
    def post(self, request):
        # Pobieramy dane (słownik ID) z żądania
        build_ids = request.data
        
        # --- POPRAWKA ---
        # Przekazujemy surowy słownik ID do walidatora.
        # Walidator sam sobie pobierze obiekty z bazy w metodzie __init__.
        validator = PCBuilderValidator(build_ids)
        
        # Uruchamiamy sprawdzanie
        validation_result = validator.validate()

        # Zwracamy wynik
        return Response(validation_result)


# --- WIDOK GŁÓWNY ---
def index(request):
    return render(request, 'index.html')

# --- GENERATOR PDF ---
@csrf_exempt
def generate_pdf_from_json(request):
    if request.method != 'POST':
        return HttpResponse("Dozwolone tylko POST", status=405)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return HttpResponse("Błędny format JSON", status=400)

    buffer = io.BytesIO()
    p = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    # --- CZCIONKI ---
    path_regular = os.path.join(settings.BASE_DIR, 'arial.ttf')
    path_bold = os.path.join(settings.BASE_DIR, 'arialbd.ttf')
    
    try:
        pdfmetrics.registerFont(TTFont('Arial', path_regular))
        font_regular = 'Arial'
        if os.path.exists(path_bold):
            pdfmetrics.registerFont(TTFont('Arial-Bold', path_bold))
            font_bold = 'Arial-Bold'
        else:
            font_bold = 'Arial'
    except Exception:
        font_regular = 'Helvetica'
        font_bold = 'Helvetica-Bold'

    # --- NAGŁÓWEK ---
    p.setFillColorRGB(0.1, 0.1, 0.1)
    p.setFont(font_bold, 24)
    p.drawString(50, height - 60, "Master PC Builder")
    
    p.setFont(font_regular, 10)
    p.setFillColorRGB(0.4, 0.4, 0.4)
    p.drawString(50, height - 80, "System doboru podzespołów komputerowych")

    now = datetime.datetime.now().strftime("%d.%m.%Y %H:%M")
    p.drawRightString(width - 50, height - 60, f"Data: {now}")
    
    p.setStrokeColorRGB(0.8, 0.8, 0.8)
    p.line(50, height - 100, width - 50, height - 100)

    p.setFillColorRGB(0, 0, 0)
    p.setFont(font_bold, 16)
    p.drawString(50, height - 140, "Specyfikacja Techniczna Zestawu")

    # --- TABELA ---
    y = height - 180
    p.setFillColorRGB(0.2, 0.2, 0.2)
    p.setFont(font_bold, 11)
    p.drawString(50, y, "KOMPONENT")
    p.drawString(200, y, "MODEL / NAZWA")
    p.drawRightString(500, y, "CENA (PLN)")
    
    p.setStrokeColorRGB(0.6, 0.6, 0.6)
    p.line(50, y - 10, width - 50, y - 10)
    
    y -= 35
    p.setFont(font_regular, 10)

    total_price = 0

    component_map = [
        ('cpu', CPU, "Procesor"),
        ('motherboard', Motherboard, "Płyta Główna"),
        ('ram', RAM, "Pamięć RAM"),
        ('gpu', GPU, "Karta Graficzna"),
        ('storage', Storage, "Dysk"),
        ('power_supply', PowerSupply, "Zasilacz"),
        ('case', Case, "Obudowa"),
        ('cooler', CPUCooler, "Chłodzenie"),
    ]

    for json_key, ModelClass, label in component_map:
        item_id = data.get(json_key)
        item_name = "---"
        item_price_val = 0.0
        
        if item_id:
            try:
                obj = ModelClass.objects.get(pk=item_id)
                item_name = obj.name
                item_price_val = float(obj.price)
                total_price += item_price_val
            except ModelClass.DoesNotExist:
                item_name = "Błąd (Produkt niedostępny)"

        p.setFillColorRGB(0, 0, 0)
        p.drawString(50, y, label)
        p.drawString(200, y, item_name[:50])
        p.drawRightString(500, y, f"{item_price_val:.2f}" if item_id else "-")
        
        p.setStrokeColorRGB(0.9, 0.9, 0.9)
        p.line(50, y - 10, width - 50, y - 10)
        y -= 25

    # --- PODSUMOWANIE ---
    y -= 20
    p.setStrokeColorRGB(0, 0, 0)
    p.line(50, y, width - 50, y)
    y -= 30
    
    p.setFont(font_bold, 14)
    p.drawString(50, y, "SUMA CAŁKOWITA:") 
    p.drawRightString(500, y, f"{total_price:.2f} PLN")

    # --- STOPKA ---
    p.setFillColorRGB(0.5, 0.5, 0.5)
    p.setFont(font_regular, 9)
    p.drawCentredString(width / 2, 30, "Dokument wygenerowany automatycznie. Nie stanowi oferty handlowej w rozumieniu Kodeksu Cywilnego.")

    p.showPage()
    p.save()
    buffer.seek(0)
    return FileResponse(buffer, as_attachment=True, filename=f'Specyfikacja_PC_{datetime.datetime.now().strftime("%Y%m%d")}.pdf')