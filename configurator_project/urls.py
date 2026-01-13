from django.contrib import admin
from django.urls import path, include
# Usunąłem import index, bo on jest już w hardware.urls i stamtąd go zaciągniemy

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # ZMIANA: Pusty cudzysłów '' zamiast 'api/'.
    # Dzięki temu Django weźmie ścieżki z hardware/urls.py dokładnie tak, jak są (czyli z jednym 'api/')
    path('', include('hardware.urls')), 
]