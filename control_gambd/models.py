import os
from django.db import models

class Vehiculo(models.Model):
    id_vehiculo = models.AutoField(primary_key=True, db_column='IDVehiculo')
    patente = models.CharField(max_length=25, null=True, blank=True, db_column='Patente')
    empresa = models.CharField(max_length=50, null=True, blank=True, db_column='Empresa')
    uso = models.CharField(max_length=50, null=True, blank=True, db_column='Uso')
    marca = models.CharField(max_length=100, null=True, blank=True, db_column='Marca')
    modelo = models.CharField(max_length=100, null=True, blank=True, db_column='Modelo')
    color = models.CharField(max_length=30, null=True, blank=True, db_column='Color')
    puertas = models.IntegerField(null=True, blank=True, db_column='Puertas')
    num_motor = models.CharField(max_length=50, null=True, blank=True, db_column='NumMotor')
    num_chasis = models.CharField(max_length=50, null=True, blank=True, db_column='NumChasis')
    combustible = models.CharField(max_length=20, null=True, blank=True, db_column='Combustible')
    tipo = models.CharField(max_length=50, null=True, blank=True, db_column='Tipo')
    anio = models.IntegerField(null=True, blank=True, db_column='Año')
    carga = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True, db_column='Carga')
    asientos = models.IntegerField(null=True, blank=True, db_column='Asientos')
    num_serie = models.CharField(max_length=100, null=True, blank=True, db_column='NumSerie')
    num_vin = models.CharField(max_length=100, null=True, blank=True, db_column='NumVIN')
    peso_bruto = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True, db_column='PesoBruto')
    odometro = models.IntegerField(null=True, blank=True, db_column='Odometro')
    horometro = models.DecimalField(max_digits=10, decimal_places=1, null=True, blank=True, db_column='Horometro')

    class Meta:
        db_table = 'Vehiculos'
        managed = False        
        verbose_name = 'Vehículo'
        verbose_name_plural = 'Vehículos'
        app_label = 'control_gambd' 

    def __str__(self):
        return f"{self.marca} {self.modelo} ({self.patente})"


class Colaborador(models.Model):
    id_personal = models.AutoField(primary_key=True, db_column='IDPersonal')
    nombre = models.CharField(max_length=512, null=True, blank=True, db_column='Nombre')
    rut = models.CharField(max_length=13, null=True, blank=True, db_column='Rut')
    mail = models.EmailField(max_length=100, null=True, blank=True, db_column='mail')
    cargo = models.CharField(max_length=100, null=True, blank=True, db_column='Cargo')
    celular = models.CharField(max_length=12, null=True, blank=True, db_column='Celular')
    activo = models.BooleanField(null=True, blank=True, db_column='Activo')

    class Meta:
        db_table = 'Colaboradores'
        managed = False       
        verbose_name = 'Colaborador'
        verbose_name_plural = 'Colaboradores'
        app_label = 'control_gambd' 

    def __str__(self):
        return f"{self.nombre} ({self.rut})"


class Obra(models.Model):
    id_obra = models.AutoField(primary_key=True, db_column='IDObra')
    nombre_obra = models.CharField(max_length=512, null=True, blank=True, db_column='NombreObra')
    base_obra = models.CharField(max_length=512, null=True, blank=True, db_column='BaseObra')
    empresa = models.CharField(max_length=50, null=True, blank=True, db_column='Empresa')
    fecha_inicio = models.DateTimeField(null=True, blank=True, db_column='Fecha_inicio')
    fecha_termino = models.DateTimeField(null=True, blank=True, db_column='Fecha_termino')
    observaciones = models.TextField(max_length=512, null=True, blank=True, db_column='Observaciones')
    presupuesto = models.IntegerField(null=True, blank=True, db_column='Presupuesto')

    class Meta:
        db_table = 'Obras'
        managed = False        
        verbose_name = 'Obra'
        verbose_name_plural = 'Obras'
        app_label = 'control_gambd' 

    def __str__(self):
        return self.nombre_obra


class Taller(models.Model):
    id_taller = models.AutoField(primary_key=True, db_column='IDTaller')
    rut = models.CharField(max_length=13, null=True, blank=True, db_column='Rut')
    raz_social = models.CharField(max_length=100, null=True, blank=True, db_column='RazSocial')
    lugar = models.CharField(max_length=512, null=True, blank=True, db_column='Lugar')
    ranking = models.IntegerField(null=True, blank=True, db_column='Ranking')
    tipo = models.CharField(max_length=100, null=True, blank=True, db_column='Tipo')
    nom_encargado = models.CharField(max_length=100, null=True, blank=True, db_column='NomEncargado')
    celular = models.CharField(max_length=12, null=True, blank=True, db_column='Celular')
    observaciones = models.TextField(max_length=512, null=True, blank=True, db_column='Observaciones')

    class Meta:
        db_table = 'Taller'
        managed = False        
        verbose_name = 'Taller'
        verbose_name_plural = 'Talleres'
        app_label = 'control_gambd' 

    def __str__(self):
        return self.raz_social or f"Taller {self.id_taller}"


class TipoMantencion(models.Model):
    id_tipo_mant = models.AutoField(primary_key=True, db_column='IDTipoMant')
    descripcion = models.CharField(max_length=100,null=True, blank=True, db_column='Descripcion')
    valor_ref = models.IntegerField(null=True, blank=True, db_column='ValorRef')

    class Meta:
        db_table = 'TipoMantencion'
        managed = False        
        verbose_name = 'Tipo de Mantención'
        verbose_name_plural = 'Tipos de Mantención'
        app_label = 'control_gambd' 


class Chofer(models.Model):
    id_chofer = models.AutoField(primary_key=True, db_column='IDChoferes')
    id_personal = models.ForeignKey('Colaborador', null=True, blank=True, on_delete=models.SET_NULL, related_name='choferes_asociados',  db_column='IDPersonal')
    id_vehiculo = models.ForeignKey('Vehiculo', null=True, blank=True, on_delete=models.SET_NULL, db_column='IDVehiculo')
    id_obra = models.ForeignKey('Obra', null=True, blank=True, on_delete=models.SET_NULL, db_column='IDObra')
    id_per_registra = models.ForeignKey('Colaborador', null=True, blank=True, on_delete=models.SET_NULL, related_name='choferes_registrados', db_column='IDPer_Registra')
    id_per_autoriza = models.ForeignKey('Colaborador', null=True, blank=True, on_delete=models.SET_NULL, related_name='choferes_autorizados', db_column='IDPer_Autoriza')
    fecha_alta = models.DateTimeField(null=True, blank=True, db_column='Fecha_Alta')
    fecha_baja = models.DateTimeField(null=True, blank=True, db_column='Fecha_Baja')
    observaciones = models.TextField(max_length=512, null=True, blank=True, db_column='Observaciones')
    lugar_guarda = models.TextField(max_length=512, null=True, blank=True, db_column='LugarGuarda')
    calificacion = models.IntegerField(null=True, blank=True, db_column='Calificacion')

    class Meta:
        db_table = 'Choferes'
        managed = False        
        verbose_name = 'Chofer'
        verbose_name_plural = 'Choferes'
        app_label = 'control_gambd' 

    def __str__(self):
        return f"Chofer ID: {self.id_chofer}"


class ObrasColaboradores(models.Model):
    id_ob_co = models.AutoField(primary_key=True, db_column='IDObCo')
    id_obra = models.ForeignKey('Obra', null=True, blank=True, on_delete=models.SET_NULL, db_column='IDObra', related_name='colaboradores')
    id_personal = models.ForeignKey('Colaborador', null=True, blank=True, on_delete=models.SET_NULL, db_column='IDPersonal', related_name='obras')
    fecha_alta = models.DateTimeField(null=True, blank=True, db_column='Fecha_Alta')
    fecha_baja = models.DateTimeField(null=True, blank=True, db_column='Fecha_Baja')
    cargo_obra = models.CharField(max_length=100, null=True, blank=True, db_column='CargoObra')

    class Meta:
        db_table = 'ObrasColaboradores'
        managed = False        
        verbose_name = 'Obra Colaborador'
        verbose_name_plural = 'Obras Colaboradores'
        app_label = 'control_gambd' 

    def __str__(self):
        return f"Obra {self.id_obra} - Colaborador {self.id_personal}"


class ObrasVehiculos(models.Model):
    id_ob_ve = models.AutoField(primary_key=True, db_column='IDObVe')
    id_obra = models.ForeignKey('Obra', null=True, blank=True, on_delete=models.SET_NULL, db_column='IDObra', related_name='vehiculos')
    id_vehiculo = models.ForeignKey('Vehiculo', null=True, blank=True, on_delete=models.SET_NULL, db_column='IDVehiculo', related_name='obras')
    fecha_alta = models.DateTimeField(null=True, blank=True, db_column='Fecha_Alta')
    fecha_baja = models.DateTimeField(null=True, blank=True, db_column='Fecha_Baja')
    id_per_registra = models.ForeignKey('Colaborador', null=True, blank=True, on_delete=models.SET_NULL, db_column='IDPer_Registra', related_name='vehiculos_registrados')
    id_per_autoriza = models.ForeignKey('Colaborador', null=True, blank=True, on_delete=models.SET_NULL, db_column='IDPer_Autoriza', related_name='vehiculos_autorizados')
    patente = models.CharField(max_length=25, null=True, blank=True, db_column='Patente')

    class Meta:
        db_table = 'ObrasVehiculos'
        managed = False       
        verbose_name = 'Obra Vehículo'
        verbose_name_plural = 'Obras Vehículos'
        app_label = 'control_gambd' 

    def __str__(self):
        return f"Obra {self.id_obra} - Vehículo {self.id_vehiculo}"
    

class ReporteJornada(models.Model):
    nID = models.AutoField(primary_key=True) 
    IDReporte = models.IntegerField(null=True)  
    IDObra = models.IntegerField(null=True) 
    IDVehiculo = models.IntegerField(null=True)  
    IDPersonal = models.IntegerField(null=True) 
    inicioReporte = models.DateTimeField(null=True, blank=True)  
    finReporte = models.DateTimeField(null=True, blank=True) 
    inicioJornada = models.DateTimeField(null=True, blank=True) 
    finJornada = models.DateTimeField(null=True, blank=True) 
    nParadas = models.IntegerField(null=True, blank=True) 
    nDistanciaRecorridaKM = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True) 
    DuracionJornada = models.TimeField(null=True, blank=True) 
    TiempoParada = models.TimeField(null=True, blank=True) 
    createdat = models.DateTimeField(null=True)  

    class Meta:
        db_table = 'Reporte_Jornada'  
        managed = True  
        app_label = 'control_gambd' 


class ReporteLugaresInteres(models.Model):
    nID = models.AutoField(primary_key=True) 
    IDReporte = models.IntegerField(null=True, blank=True)  
    IDObra = models.IntegerField(null=True, blank=True)     
    IDVehiculo = models.IntegerField(null=True, blank=True)  
    IDPersonal = models.IntegerField(null=True, blank=True) 
    Entrada = models.DateTimeField(null=True, blank=True)
    Salida = models.DateTimeField(null=True, blank=True)
    strNombre = models.CharField(max_length=1024, null=True, blank=True)
    nDistanciaRecorridaKM = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True) 
    Duracion = models.TimeField(null=True, blank=True) 
    createdat = models.DateTimeField(null=True, blank=True) 

    class Meta:
        db_table = 'Reporte_LugaresInteres'  
        managed = True  
        app_label = 'control_gambd' 


class ReporteParadas(models.Model):
    nID = models.AutoField(primary_key=True) 
    IDReporte = models.IntegerField(null=True, blank=True)  
    IDObra = models.IntegerField(null=True, blank=True)     
    IDVehiculo = models.IntegerField(null=True, blank=True)  
    IDPersonal = models.IntegerField(null=True, blank=True) 
    Inicio = models.DateTimeField(null=True, blank=True)
    Fin = models.DateTimeField(null=True, blank=True)
    strUbicacion = models.TextField(null=True, blank=True)
    dbLon = models.DecimalField(max_digits=10, decimal_places=7,null=True, blank=True)  # Longitud
    dbLat = models.DecimalField(max_digits=10, decimal_places=7,null=True, blank=True)  # Latitud
    Duracion = models.TimeField(null=True, blank=True) 
    createdat = models.DateTimeField(null=True, blank=True) 

    class Meta:
        db_table = 'Reporte_Paradas'  
        managed = True  
        app_label = 'control_gambd' 


class ReporteExcesoVelocidad(models.Model):
    nID = models.AutoField(primary_key=True) 
    IDReporte = models.IntegerField(null=True, blank=True)  
    IDObra = models.IntegerField(null=True, blank=True) 
    IDVehiculo = models.IntegerField(null=True, blank=True)
    IDPersonal = models.IntegerField(null=True, blank=True)
    Fecha = models.DateTimeField(null=True, blank=True)
    nVelocidad = models.IntegerField(null=True, blank=True)
    strUbicacion = models.TextField(null=True, blank=True)
    dbLon = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)  # Longitud
    dbLat = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)  # Latitud
    createdat = models.DateTimeField(null=True, blank=True) 

    class Meta:
        db_table = 'Reporte_ExcesoVelocidad'  
        managed = True  
        app_label = 'control_gambd' 





