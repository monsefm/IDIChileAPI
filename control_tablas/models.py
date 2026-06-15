import os
from django.db import models

# Create your models here.
class TableCar(models.Model):
    nID = models.IntegerField(primary_key=True)
    strTEID = models.CharField(max_length=23, null=True, blank=True)
    strCarNum = models.CharField(max_length=23, null=True, blank=True) #Nombre Patente
    strTESim = models.CharField(max_length=23)
    nTEType = models.SmallIntegerField()
    strGroupName = models.CharField(max_length=512, null=True, blank=True) #Nombre de Obra
    strOwnerName = models.CharField(max_length=31, null=True, blank=True) #Nombre de Empresa
    strOwnerTel = models.CharField(max_length=512, null=True, blank=True)
    strOwnerAddress = models.CharField(max_length=512, null=True, blank=True) #Uso del vehiculo
    strRemark = models.CharField(max_length=512, null=True, blank=True) #Modelo de vehiculo
    strIconID = models.CharField(max_length=7, null=True, blank=True)
    nFuelBoxSize = models.IntegerField()
    nMileageInit = models.IntegerField()
    nInterval = models.IntegerField(null=True, blank=True)
    nOverSpeed = models.IntegerField(null=True, blank=True)
    nSMSNoticeState = models.IntegerField()
    strSMSNoticeTel1 = models.CharField(max_length=23, null=True, blank=True)
    strSMSNoticeTel2 = models.CharField(max_length=23, null=True, blank=True)
    strSMSNoticeTel3 = models.CharField(max_length=23, null=True, blank=True)
    strNoticeEmail1 = models.CharField(max_length=100, null=True, blank=True)
    strNoticeEmail2 = models.CharField(max_length=100, null=True, blank=True)
    strNoticeEmail3 = models.CharField(max_length=100, null=True, blank=True)
    strPassword = models.CharField(max_length=23, null=True, blank=True)
    nCreateTime = models.IntegerField(null=True, blank=True)
    nSwitchType = models.IntegerField(null=True, blank=True)
    strInfo = models.CharField(max_length=4000, null=True, blank=True)
    strOpenID = models.CharField(max_length=127, null=True, blank=True)

    class Meta:
        db_table = 'Table_car'
        managed = False
        app_label = 'control_tablas'
    

