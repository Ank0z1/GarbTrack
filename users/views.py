from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from .forms import LoginForm, RegistrationForm
from .models import UserProfile


def landing_redirect(request):
    """Redirect anonymous users to login and authenticated ones to dashboard."""
    if request.user.is_authenticated:
        return redirect('dashboard:dashboard-home')
    return redirect('users:login')


@require_http_methods(["GET", "POST"])
def register_view(request):
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Регистрация успешна!')
            return redirect('dashboard:dashboard-home')
        messages.error(request, 'Ошибка регистрации. Проверьте данные.')
    else:
        form = RegistrationForm()

    return render(request, 'users/register.html', {'form': form})


@require_http_methods(["GET", "POST"])
def login_view(request):
    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f'Добро пожаловать, {user.username}!')
            return redirect('dashboard:dashboard-home')
        messages.error(request, 'Ошибка входа. Проверьте логин и пароль.')
    else:
        form = LoginForm()

    return render(request, 'users/login.html', {'form': form})


def logout_view(request):
    logout(request)
    messages.info(request, 'Вы вышли из системы.')
    return redirect('users:login')


@login_required
def profile_view(request):
    profile = get_object_or_404(UserProfile, user=request.user)
    return render(
        request,
        'users/profile.html',
        {
            'profile': profile,
        },
    )


@login_required
@require_http_methods(["POST"])
def regenerate_api_key_view(request):
    profile = get_object_or_404(UserProfile, user=request.user)
    profile.regenerate_api_key()
    messages.success(request, 'API-ключ успешно обновлён.')
    return redirect('users:profile')