from django.urls import path
from .views import (
    CPUListAPI, MotherboardListAPI, RAMListAPI, GPUListAPI,
    StorageListAPI, PowerSupplyListAPI, CaseListAPI, CPUCoolerListAPI,
    ValidateBuildAPI,  # <--- DODAŁEM IMPORT TEGO WIDOKU
    index, generate_pdf_from_json
)

urlpatterns = [
    # Strona główna
    path('', index, name='home'),

    # API - Listy części
    path('api/cpus/', CPUListAPI.as_view(), name='cpu-list'),
    path('api/motherboards/', MotherboardListAPI.as_view(), name='motherboard-list'),
    path('api/rams/', RAMListAPI.as_view(), name='ram-list'),
    path('api/gpus/', GPUListAPI.as_view(), name='gpu-list'),
    path('api/storage/', StorageListAPI.as_view(), name='storage-list'),
    path('api/powersupply/', PowerSupplyListAPI.as_view(), name='powersupply-list'),
    path('api/cases/', CaseListAPI.as_view(), name='case-list'),
    path('api/coolers/', CPUCoolerListAPI.as_view(), name='cooler-list'),

    # API - WALIDACJA (To jest ten nowy endpoint)
    path('api/validate-build/', ValidateBuildAPI.as_view(), name='validate-build'),

    # GENEROWANIE PDF
    path('api/generate-pdf/', generate_pdf_from_json, name='generate-pdf'),
]