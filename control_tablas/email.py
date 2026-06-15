from django.core.mail import send_mail

def send(request):
    send_mail(
        subject='Prueba de correo',
        message='Este es un correo de prueba enviado desde Django.',
        from_email='infoGAM@idichile.com',  # Puede ser el valor de DEFAULT_FROM_EMAIL.
        recipient_list=['monse.fm@gmail.com'],  # Cambia por una dirección válida.
        fail_silently=False,
    )