from django.contrib.auth.decorators import login_required
from django.shortcuts import render


@login_required
def cameras_list(request):
    demo_cameras = [
        {"name": "Площадка №1", "address": "ул. Лесная, 12", "status": "active", "last_check": "10 мин назад"},
        {"name": "ТЦ Север", "address": "пр-т Победы, 45", "status": "inactive", "last_check": "40 мин назад"},
        {"name": "ЖК Самара-Сити", "address": "ул. Дачная, 7", "status": "active", "last_check": "3 мин назад"},
    ]
    return render(
        request,
        "cameras/list.html",
        {
            "cameras": demo_cameras,
        },
    )
