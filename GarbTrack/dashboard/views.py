from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render

@login_required
def dashboard_home(request):
    """Главная страница дашборда"""
    context = {
        'title': 'Дашборд GarbTrack',
        'user': request.user,
        'total_cameras': 5,  # Заглушка - потом заменим на реальные данные
        'active_cameras': 3,
        'filled_containers': 2,
    }
    return render(request, 'dashboard/home.html', context)

@login_required
def dashboard_stats(request):
    """API для статистики (для AJAX запросов)"""
    data = {
        'total_cameras': 5,
        'active_cameras': 3, 
        'filled_containers': 2,
        'containers_ready_for_pickup': 2,
    }
    return JsonResponse(data)