from django.db import models

# Create your models here.
class RegistroLogs(models.Model):
    nID = models.AutoField(primary_key=True) 
    idEmpresa = models.IntegerField(null=True, blank=True) 
    IDObra = models.IntegerField(null=True, blank=True)  
    Duracion = models.TimeField(null=True, blank=True) 
    strMetodo = models.CharField(max_length=200, null=True, blank=True)
    strEstado = models.CharField(max_length=12, null=True, blank=True)  
    strError = models.CharField(max_length=2560, null=True, blank=True)  
    createdat = models.DateTimeField() 

    class Meta:
        db_table = 'Registro_Logs'  
        managed = True  
        app_label = 'reporte_logs' 