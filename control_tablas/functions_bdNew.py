import os
from control_tablas.Newutils import *
from control_tablas.models import *
from control_gambd.models import *
from reporte_logs.models import *
import pandas as pd
import geopandas as gpd
from django.db.models import Max
from datetime import datetime, timedelta, time
from django.db import IntegrityError
import numpy as np

def guardarFullDB(fechaInicio_full, fechaFinal_full, empresa, obra,df_visitas,df_resumen,df_detencion,df_exceso, titulo_col_paradas,metadata_car):
    print('guadarDB')
    error_list = []
    #FECHA CREACION DE REPORTE
    currentFecha = datetime.now()
    createdat = currentFecha.strftime('%Y-%m-%d %H:%M:%S')
        
    #REVISAR TABLA REPORTE RESUMEN Y VER EL MAYOR ID
    idMax = ReporteJornada.objects.aggregate(Max('IDReporte'))['IDReporte__max']
    currentID = 1

    #metadata_car['id_vehiculo'] = metadata_car['strCarNum'].apply(obtener_IDVehiculo)
    #metadata_car['id_personal'] = metadata_car['id_vehiculo'].apply(obtener_IDPersonal)
    #metadata_car['Chofer'] = metadata_car['id_personal'].apply(obtener_NomPersonal)
    
    #OBTENER DATOS ADIONALES DB GAMBD
    idEmpresa=0
    IDObra=0 
    
    obra_query = Obra.objects.filter(nombre_obra=obra).first()
    if obra_query:
        IDObra = obra_query.id_obra

    # Verificar si hay registros
    if idMax:        
        currentID = int(idMax) + 1

    try:
        #INGRESO REPORTE JORNADA
        if not df_resumen.empty:
            r_resumen = saveRepJ(fechaInicio_full,fechaFinal_full,df_resumen,currentID,IDObra,titulo_col_paradas,metadata_car,createdat)
            if r_resumen['status'] == 'error':
                error_list.append(r_resumen['mensaje'])
        
        #INGRESO REPORTE VISITAS INTERES

        if not df_visitas.empty:
            r_visitas = saveRepLI(df_visitas,currentID,IDObra,metadata_car,createdat)
            if r_visitas['status'] == 'error':
                error_list.append(r_visitas['mensaje'])
        
        #INGRESO REPORTE DETENCION
        if not df_detencion.empty:
            r_detencion = saveRepD(df_detencion,currentID,IDObra,metadata_car,createdat)
            if r_detencion['status'] == 'error':
                error_list.append(r_detencion['mensaje'])
        
        
        #INGRESO REPORTE EXCESO DE VELOCIDAD
        if not df_exceso.empty:
            r_exceso = saveRepE(df_exceso,currentID,IDObra,metadata_car,createdat)
            if r_exceso['status'] == 'error':
                error_list.append(r_exceso['mensaje'])
        

        return ({"status": 'success', "mensaje": error_list})
    
    except Exception as e:
        print(str(e))       
        return ({"status": 'error', "mensaje": str(e)})


            
def saveRepJ(fechaInicio_full,fechaFinal_full,df_resumen,currentID,IDObra,titulo_col_paradas,metadata_car,createdat):
    print('saveRepJ')   
    reporte_resumen = []   
    try:       
        for index, row in df_resumen.iterrows():            
           
            #Obtener Duracion en Segundos            
            if row['Duración Jornada'] == '-' or row['Duración Jornada'] == '':
                duracion = None
                duracion_time = None
            else: 

                h, m, s = map(int, row['Duración Jornada'].split(':'))
                duracion_timedelta = timedelta(hours=h, minutes=m, seconds=s)
                
                duracion = int(duracion_timedelta.total_seconds()) 
                    
                hours = duracion // 3600
                minutes = (duracion % 3600) // 60
                seconds = duracion % 60  
                
                # Crear objeto time
                duracion_time = time(hour=hours, minute=minutes, second=seconds)
             
            h, m, s = map(int, row['Tiempo en Paradas'].split(':'))
            tiempo_timedelta = timedelta(hours=h, minutes=m, seconds=s)
            tiempo_parada = int(tiempo_timedelta.total_seconds())
             
            hours = tiempo_parada // 3600
            minutes = (tiempo_parada % 3600) // 60
            seconds = tiempo_parada % 60            
            tiempo_parada_time = time(hour=hours, minute=minutes, second=seconds)
          
            infoCar = metadata_car.loc[metadata_car['strCarNum'] == row['Patente']]
           
            #strOwnerAddress', 'strInfo','strRemark'            
            reporte_resumen.append(ReporteJornada(
                IDReporte=currentID,
                IDObra=IDObra,
                IDVehiculo=infoCar['IDVehiculo'].iloc[0],
                IDPersonal= None if pd.isna(infoCar['IDPersonal'].iloc[0]) else int(infoCar['IDPersonal'].iloc[0]),
                inicioReporte=fechaInicio_full,
                finReporte=fechaFinal_full,             
                inicioJornada=row['Inicio Jornada']  if row['Inicio Jornada'] and row['Inicio Jornada'] != '-' and row['Inicio Jornada'] != '' else None,
                finJornada=row['Fin Jornada']  if row['Fin Jornada'] and row['Fin Jornada'] != '-' and row['Fin Jornada'] != ''  else None,
                nParadas=row[titulo_col_paradas] if row[titulo_col_paradas] != '-' else None,
                nDistanciaRecorridaKM=row['Distancia Recorrida (Km)'],
                DuracionJornada = duracion_time,
                TiempoParada = tiempo_parada_time,
                createdat=createdat           
                 
            ))

        ReporteJornada.objects.bulk_create(reporte_resumen)
        return ({"status": 'success', "mensaje": 'Reporte Jornada guardado'})
    except IntegrityError as e:
        print(f"Error al guardar los datos: {e}")
        return ({"status": 'error', "mensaje": f"[Reporte Jornada]: {str(e)}"})


def saveRepLI(df_visitas,currentID,IDObra,metadata_car,createdat):
    print('saveRepLI')
    reporte_visita = []   
    try:        
        for index, row in df_visitas.iterrows():
            #Obtener Duracion en SEgundos
            #print(row)
            if row['Duración'] == '-' or row['Duración'] == '':
                duracion = None
                duracion_time = None
            else: 
                h, m, s = map(int, row['Duración'].split(':'))
                duracion_timedelta = timedelta(hours=h, minutes=m, seconds=s)
                duracion = int(duracion_timedelta.total_seconds())

                hours = duracion // 3600
                minutes = (duracion % 3600) // 60
                seconds = duracion % 60                
                # Crear objeto time
                duracion_time = time(hour=hours, minute=minutes, second=seconds)

            # Crea una nueva instancia de Reporte
            infoCar = metadata_car.loc[metadata_car['strCarNum'] == row['Patente']]
            reporte_visita.append(ReporteLugaresInteres(
                IDReporte = currentID,
                IDObra = IDObra,
                IDVehiculo = infoCar['IDVehiculo'].iloc[0], 
                IDPersonal = None if pd.isna(infoCar['IDPersonal'].iloc[0]) else int(infoCar['IDPersonal'].iloc[0]),                
                Entrada = row['Entrada'] if row['Entrada'] and row['Entrada'] != '-' and row['Entrada'] != '' else None,
                Salida = row['Salida'] if row['Salida'] and row['Salida'] != '-' and row['Salida'] != '' else None,
                strNombre = row['Nombre'], 
                nDistanciaRecorridaKM = row['Distancia Recorrida (kilometros)'],
                Duracion = duracion_time,             
                createdat = createdat
                
            ))

        ReporteLugaresInteres.objects.bulk_create(reporte_visita)
             
        return ({"status": 'success', "mensaje": 'Reporte Lugares de Interés guardado'})
    except IntegrityError as e:
        return ({"status": 'error', "mensaje": f"[Reporte Visitas a Puntos de Interés]: {str(e)}"})



def saveRepD(df_detencion,currentID,IDObra,metadata_car,createdat):    
    print('saveRepD')
    print(df_detencion.columns)
    reporte_detencion = []

    try:       
        
        for index, row in df_detencion.iterrows():            
            #Obtener Duracion en SEgundos
            h, m, s = map(int, row['Duración'].split(':'))
            duracion_timedelta = timedelta(hours=h, minutes=m, seconds=s)
            duracion = int(duracion_timedelta.total_seconds())

            hours = duracion // 3600
            minutes = (duracion % 3600) // 60
            seconds = duracion % 60  
              
            # Crear objeto time
            duracion_time = time(hour=hours, minute=minutes, second=seconds)

            #Extraccion de coordenadas
            lat, lon = extraerCoors(row['Ubicación'])
            infoCar = metadata_car.loc[metadata_car['strCarNum'] == row['Patente']]
          
            reporte_detencion.append(ReporteParadas(
                IDReporte = currentID,
                IDObra = IDObra,
                IDVehiculo = infoCar['IDVehiculo'].iloc[0],
                IDPersonal = None if pd.isna(infoCar['IDPersonal'].iloc[0]) else int(infoCar['IDPersonal'].iloc[0]),       
                Inicio = row['Inicio'],
                Fin = row['Fin'],
                strUbicacion = row['Ubicación'],
                dbLon = float(lon),
                dbLat = float(lat),
                Duracion = duracion_time,
                createdat = createdat
            ))
            
        ReporteParadas.objects.bulk_create(reporte_detencion)
            
        return ({"status": 'success', "mensaje": 'Reporte Detenciones guardado'})
    except IntegrityError as e:
        return ({"status": 'error', "mensaje": f"[Reporte Detenciones]: {str(e)}"})


def saveRepE(df_exceso,currentID,IDObra,metadata_car,createdat):
    print('saveRepE')
    reporte_exceso = []   
    try:
        for index, row in df_exceso.iterrows():          
            lat, lon = extraerCoors(row['Ubicación'])
            infoCar = metadata_car.loc[metadata_car['strCarNum'] == row['Patente']]
            # Crea una nueva instancia de Reporte
            reporte_exceso.append(ReporteExcesoVelocidad(
                IDReporte = currentID,
                IDObra = IDObra,
                IDVehiculo = infoCar['IDVehiculo'].iloc[0],
                IDPersonal = None if pd.isna(infoCar['IDPersonal'].iloc[0]) else int(infoCar['IDPersonal'].iloc[0]),         
                Fecha = row['Fecha'],
                nVelocidad = row['Velocidad'],                
                strUbicacion = row['Ubicación'],
                dbLon = float(lon),
                dbLat = float(lat),
                createdat = createdat
            ))
            
        ReporteExcesoVelocidad.objects.bulk_create(reporte_exceso)
        return ({"status": 'success', "mensaje": 'Reporte Exceso de Velocidad guardado'})
    except IntegrityError as e:
        return ({"status": 'error', "mensaje": f"[Reporte Exceso de Velocidad]: {str(e)}"})




def guardarLogDB(id_empresa, id_obra, duracion, metodo, estado, error=None):
   
    duracionFinal = timedelta_a_time(duracion)
     
    #FECHA CREACION DE REPORTE
    currentFecha = datetime.now()
    createdat = currentFecha.strftime('%Y-%m-%d %H:%M:%S')           

    try:
        RegistroLogs.objects.create(
        idEmpresa=int(id_empresa),
        IDObra=int(id_obra),
        Duracion=duracionFinal,
        strMetodo=metodo,
        strEstado=estado,
        strError=error,
        createdat=createdat
    )
    
        print(f"Log creado - ok")
    except IntegrityError as e:
        return ({"status": 'error', "mensaje": str(e)})


def obtener_IDPersonal(IDVehiculo):
    id_personal = list(Chofer.objects.filter(id_vehiculo=IDVehiculo).values_list('id_personal', flat = True).distinct())
    
    return id_personal[0] if len(id_personal) > 0 else np.nan

# Función para obtener el id del vehículo
def obtener_IDVehiculo(patente):
    id_vehiculo = list(Vehiculo.objects.filter(patente=patente).values_list('id_vehiculo', flat = True).distinct())
    return id_vehiculo[0] if len(id_vehiculo) > 0 else np.nan

def obtener_NomPersonal(id_personal):
    print(id_personal)
    if pd.isna(id_personal):
        return  'Chofer No Identificado'
    else:
        nombre = list(Colaborador.objects.filter(id_personal=id_personal).values_list('nombre', flat = True).distinct())
        return nombre[0] if len(nombre) > 0 else 'Chofer No Identificado'

# Función para obtener el uso del vehículo
def obtener_usoVehiculo(patente):
    uso_vehiculo = list(Vehiculo.objects.filter(patente=patente).values_list('uso', flat = True).distinct())
    return uso_vehiculo[0] if len(uso_vehiculo) > 0 else None