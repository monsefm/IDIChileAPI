import os
from control_tablas.jornadas import *
from control_tablas.shape_lista import *
from control_tablas.tipo_parada import *
import datetime
import pytz
import pandas as pd
import geopandas as gpd
from shapely.geometry import Point, LineString
from django.http import JsonResponse, HttpResponse
from pathlib import Path
from geopy.distance import geodesic
import folium
#import matplotlib.pyplot as plt
#import contextily as ctx
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
from PIL import Image, ImageDraw, ImageFont
from django.core.mail import EmailMessage
from django.conf import settings
from django.core.files import File
from io import BytesIO


'''
def procesarDatos(strTEID, patente, chofer, modelo, df_full_data, uso_vehiculo, obra, minDetencion):
    tabla_df = df_full_data[df_full_data['strTEID'] == strTEID]
    nombre_shape = f"Paradas_{shape_lista[uso_vehiculo]}.shp"
    titulo_col_paradas = None

    #PROCESAMIENTO DE DATOS - INTERSECCION CON POLIGONOS    
    df_datos_proc = obtenerDatosInterseccion(tabla_df,nombre_shape, patente, chofer) 

    #REPORTE - VISITAS A PUNTOS DE INTERES               
    df_response, total_par, total_dur, total_dis = procesarVisitas(df_datos_proc, patente, obra, uso_vehiculo) 

    #REPORTE - JORNADA VEHICULOS Y DETENCION DE VEHICULOS
    df_response2, df_response3, df_response4, titulo_col_paradas =  obtenerRepsVehiculo(df_datos_proc,obra,minDetencion,uso_vehiculo, modelo, total_par, total_dur, total_dis, patente, chofer)


'''

def calcularDistancia(fila, df_datos):
    start_index = df_datos[df_datos['nID'] == fila['ID_Start']].index
    end_index = df_datos[df_datos['nID'] == fila['ID_End']].index

    if start_index.empty or end_index.empty:
        return None

    start_index = start_index[0]
    end_index = end_index[0]
  
    rango_datos = df_datos.loc[start_index:end_index]
    
    distancia_total = 0.0

    # Calcular las distancias entre geometrías consecutivas
    for i in range(1, len(rango_datos)):
        geometry_actual = rango_datos.iloc[i - 1]["geometry"]
        geometry_siguiente = rango_datos.iloc[i]["geometry"]

        if isinstance(geometry_actual, Point) and isinstance(geometry_siguiente, Point):
            if rango_datos.iloc[i - 1]["nSpeed"] == 0 and rango_datos.iloc[i]["nSpeed"] == 0:
                distancia_total+= 0
            else:
                coords_actual = (geometry_actual.y, geometry_actual.x)
                coords_siguiente = (geometry_siguiente.y, geometry_siguiente.x)
                distancia_total += geodesic(coords_actual, coords_siguiente).meters

    return int(distancia_total)

def obtenerDatosInterseccion(df_datos,nombre_shape, patente, chofer, ref_coor):
    print(f"obtenerDataInterseccion")
    if len(df_datos) == 0:
        return ({"response": pd.DataFrame()})
    
    epsg = 32719
    if ref_coor:
        epsg = 32718
        
    dir_shapes = f"E:/Data/General Shapes/{nombre_shape}"

    #Convertir nTime a formato yyyy-mm-dd hh:mm:ss
    df_datos['nTimeReal'] = pd.to_datetime(df_datos['nTime'], unit='s') 
    df_datos['nTimeReal'] = df_datos['nTimeReal'] - pd.to_timedelta(3, unit='hours')
 
    
    #EPSG: 4326 (grados) 3857(metros)
    #Crear geometria en df_datos
    df_datos['geometry'] = df_datos.apply(lambda row: Point(row['dbLon'], row['dbLat']), axis=1)
    gdf_datos = gpd.GeoDataFrame(df_datos, geometry='geometry', crs='EPSG:4326')
   
    #try:
    gdf_visitas = gpd.read_file(dir_shapes)
    gdf_visitas = gdf_visitas.set_geometry('geometry')
    gdf_visitas = gdf_visitas.to_crs("EPSG:4326")

    #Union espacial entre geodataframes
    joined = gpd.sjoin(gdf_datos, gdf_visitas, how='left', predicate='within') 
    joined['Nombre'] = joined['Nombre'].fillna('fuera_lugar')

    #Dataframe resultante
    result = joined[['nID', 'strTEID', 'nTime', 'nTimeReal', 'Nombre','nSpeed' ,'geometry']]        
    result_sorted = result.sort_values(by='nID').reset_index(drop=True)   
    result_sorted['Patente'] = [patente] * len(result_sorted)
    result_sorted['Chofer'] = [chofer] * len(result_sorted)
    
    return result_sorted

def procesarVisitas_old(df_datos, patente,obra, uso_vehiculo):
    print(f'procesarVisitas')
    if len(df_datos) == 0:
        return ({"response": pd.DataFrame()})
    
    '''dir_shapes = f"E:/Data/General Shapes/{nombre_shape}"

    #Convertir nTime a formato yyyy-mm-dd hh:mm:ss
    df_datos['nTimeReal'] = pd.to_datetime(df_datos['nTime'], unit='s') 
    df_datos['nTimeReal'] = df_datos['nTimeReal'] - pd.to_timedelta(3, unit='hours')
 
    
    #EPSG: 4326 (grados) 3857(metros)
    #Crear geometria en df_datos
    df_datos['geometry'] = df_datos.apply(lambda row: Point(row['dbLon'], row['dbLat']), axis=1)
    gdf_datos = gpd.GeoDataFrame(df_datos, geometry='geometry', crs='EPSG:4326')
    gdf_datos.transform(32719)
   

    #try:
    gdf_visitas = gpd.read_file(dir_shapes)
    gdf_visitas = gdf_visitas.set_geometry('geometry') 
    gdf_visitas = gdf_visitas.to_crs("EPSG:32719")

    #Crear buffer
    buffer_distance = 20 #metros
    # Realizar la unión espacial utilizando el buffer (intersección con el buffer)
    #gdf_visitas['geometry_buffer'] = gdf_visitas.buffer(buffer_distance, quadsegs=20)
    #gdf_visitas['geometry_buffer'] = gdf_visitas['geometry_buffer'].set_crs("EPSG:32719", allow_override=True) borrar
    #gdf_visitas = gdf_visitas.set_geometry('geometry_buffer')
    #gdf_visitas = gdf_visitas.to_crs("EPSG:4326") borrar

    #Union espacial entre geodataframes
    joined = gpd.sjoin(gdf_datos, gdf_visitas, how='left', predicate='within') borrar
    #gdf_datos = gdf_datos.to_crs(gdf_visitas.crs) borrar
    #joined = gpd.sjoin(gdf_datos, gdf_visitas, how='left', predicate='within')
    joined['Nombre'] = joined['Nombre'].fillna('fuera_lugar')

    #Dataframe resultante
    result = joined[['nID', 'strTEID', 'nTime', 'nTimeReal', 'Nombre','nSpeed' ,'geometry']]        
    result_sorted = result.sort_values(by='nID').reset_index(drop=True)   
    
    CAmbiar distancias a EPSDG 32719
    '''

    result_sorted = df_datos 

    # 1. Extraer primera y última fila
    primera_fila = result_sorted.iloc[[0]]  # Mantener como DataFrame
    ultima_fila = result_sorted.iloc[[-1]]  # Mantener como DataFrame  
    penultima_fila = result_sorted.iloc[[-2]]  # Mantener como DataFrame   

    df_procesado = result_sorted.iloc[1:-1].copy()  # Excluir primera y  última fila
    df_blocks = result_sorted.iloc[:-1].copy() 

    # Asegurarse de que 'Block' se cree correctamente
    df_procesado["ID"] = (df_procesado["Nombre"] != df_procesado["Nombre"].shift()).cumsum()
    df_blocks["Block"] = (result_sorted["Nombre"] != result_sorted["Nombre"].shift()).cumsum() 

    # Verifica que la columna 'Block' está en el DataFrame
    if 'ID' not in df_procesado.columns:
        raise KeyError("La columna 'Block' no se creó correctamente.")
    
    if 'Block' not in df_blocks.columns:
        raise KeyError("La columna 'Block' no se creó correctamente.")


    # Agrupar por bloques y calcular la duración
    blocks = df_procesado.groupby("ID").agg(
        Entrada=("nTimeReal", "min"),
        Salida=("nTimeReal", "max"),
        Nombre=("Nombre", "first"),        
        ID_Start=("nID", "first"),
        ID_End=("nID", "last"),
        Velocidad=("nSpeed", "min")
    ).reset_index()

    # Calcular la duración de cada bloque
    blocks["Duración"] = (blocks["Salida"] - blocks["Entrada"]).dt.total_seconds()
    blocks["Duración"] = blocks['Duración'].apply(
    lambda x: str(datetime.timedelta(seconds=int(x)))
    )

    #Preparar primer y ultima fila de dataframe
    hora_inicio_str = jornadas[obra.upper()][uso_vehiculo.upper()][0]
    hora_final_str = jornadas[obra.upper()][uso_vehiculo.upper()][1]

    hora_inicio = datetime.datetime.strptime(hora_inicio_str, "%H:%M:%S")
    hora_final = datetime.datetime.strptime(hora_final_str, "%H:%M:%S")

    #formato datetime
    primera_hora = primera_fila['nTimeReal'].iloc[0]
    ultima_hora = ultima_fila['nTimeReal'].iloc[0] 

    print(f"{str(primera_hora.time())} y {str(hora_inicio.time())}")

    # Calcular la duración
    duracion_primero = primera_hora - hora_inicio
    duracion_ultimo = hora_final - ultima_hora

    duracion_primero_str = str(datetime.timedelta(seconds=int(duracion_primero.total_seconds()))).split(', ')
    duracion_ultimo_str = str(datetime.timedelta(seconds=int(duracion_ultimo.total_seconds()))).split(', ') 

    d_primero = duracion_primero_str[1]
    d_ultimo = duracion_ultimo_str[1]

    nuevo_primero = pd.DataFrame({'ID': [0], 'Entrada': ['-'], 'Salida': [primera_fila['nTimeReal'].iloc[0]],'Nombre': [primera_fila['Nombre'].iloc[0]], 'ID_Start':[primera_fila['nID'].iloc[0]], 'ID_End':[primera_fila['nID'].iloc[0]], 'Duración':[str(d_primero)], 'Velocidad': [primera_fila['nSpeed'].iloc[0]]})
    nuevo_ultimo = pd.DataFrame({'ID': [len(blocks)+1], 'Entrada': [ultima_fila['nTimeReal'].iloc[0]], 'Salida': ['-'],'Nombre': [ultima_fila['Nombre'].iloc[0]], 'ID_Start':[ultima_fila['nID'].iloc[0]], 'ID_End':[ultima_fila['nID'].iloc[0]], 'Duración':[str(d_ultimo)], 'Velocidad': [ultima_fila['nSpeed'].iloc[0]]})

    df_final = pd.concat([nuevo_primero, blocks, nuevo_ultimo], ignore_index=True)
    

    #Calcular distancia de cada bloque
    blocks_d = df_blocks.groupby("Block").agg(
        Entrada=("nTimeReal", "min"),
        Salida=("nTimeReal", "max"),
        Nombre=("Nombre", "first"),        
        ID_Start=("nID", "first"),
        ID_End=("nID", "last")
    ).reset_index()

    print(f"largo bloques: {len(blocks_d)}")

    blocks_d["Distancia"] = blocks_d.apply(lambda row: calcularDistancia(row, result_sorted), axis=1)
    col_distancia = blocks_d[["Distancia"]].reset_index(drop=True)
    print(f"largo col_distancia {len(col_distancia)}")
    first_distancia = pd.DataFrame({'Distancia': [0]})
    coords_actual = ((penultima_fila['geometry'].iloc[0]).y, (penultima_fila['geometry'].iloc[0]).x)
    coords_siguiente = ((ultima_fila['geometry'].iloc[0]).y, (ultima_fila['geometry'].iloc[0]).x)    
    ultima_distancia = pd.DataFrame({'Distancia':[geodesic(coords_actual, coords_siguiente).meters]})
    full_distancias = pd.concat([first_distancia,col_distancia, ultima_distancia], ignore_index=True)
    print(full_distancias)

    if len(full_distancias) != len(df_final):
        raise ValueError("La longitud de full_distancias no coincide con la de df_final.")

    df_final["Distancia Recorrida (kilometros)"] = full_distancias["Distancia"].values
    df_final['Patente'] = [patente] * len(df_final)

    primer_reg = df_final.index[0]
    ultimo_reg = df_final.index[-1]

    df_fil = df_final[
    (df_final['Nombre'] != 'fuera_lugar') 
    ]
    df_filtrado = df_fil[
    (df_final['Entrada'] != df_final['Salida']) 
    ]  
    col_select = ['Patente', 'Entrada', 'Salida', 'Duración', 'Nombre', 'Distancia Recorrida (kilometros)']
    df_respuesta = df_filtrado[col_select].copy()
   
    print('df_respuesta')
    print(df_respuesta)
    return df_respuesta 

    #except Exception as e:
    #    return JsonResponse({"error": str(e)}, status=400)

def obtenerJornadaVehiculo(df_datos, obra):    
    print('obtenerJornadaVeh')
    result_sorted = df_datos 

    df_datos_aux = result_sorted[result_sorted['nSpeed'] > 0]
    first_id = df_datos_aux.iloc[0]['nID']
    last_id = df_datos_aux.iloc[-1]['nID']
    
    if (first_id-1) in result_sorted['nID'].values:
        first_id = first_id-1

    df_datos_jornada =  result_sorted[(result_sorted['nID'] >= first_id) & (result_sorted['nID'] <= last_id)]   
      
    # Calcular la duración 
    primer_reg = df_datos_jornada.iloc[0]      
    ultimo_reg = df_datos_jornada.iloc[-1]
    duracion = (ultimo_reg['nTimeReal'] - primer_reg['nTimeReal']).total_seconds()
    duracion = str(datetime.timedelta(seconds=int(duracion)))

    #Calculo de Distancia
    distancias = [0]  # La primera fila siempre tiene distancia 0

    for i in range(1, len(df_datos_jornada)):
        geometry_anterior = df_datos_jornada.iloc[i - 1]["geometry"]
        geometry_actual = df_datos_jornada.iloc[i]["geometry"]

        if isinstance(geometry_actual, Point) and isinstance(geometry_anterior, Point):
            if df_datos_jornada.iloc[i - 1]["nSpeed"] == 0 and df_datos_jornada.iloc[i]["nSpeed"] == 0:
                distancias.append(0)
            else:
                distancia = geodesic(
                    (geometry_anterior.y, geometry_anterior.x), 
                    (geometry_actual.y, geometry_actual.x)
                ).meters  # Obtener en metros
                distancias.append(distancia)

    # Agregar las distancias calculadas al DataFrame
    df_datos_jornada["Distancia"] = distancias

    #Proceso de Paradas con GroupBy
    df_blocks = df_datos_jornada.copy() 

    # Asegurarse de que 'Block' se cree correctamente    
    df_blocks["Block"] = (result_sorted["Nombre"] != result_sorted["Nombre"].shift()).cumsum() 

    # Verifica que la columna 'Block' está en el DataFrame    
    if 'Block' not in df_blocks.columns:
        raise KeyError("La columna 'Block' no se creó correctamente.")


    # Agrupar por bloques y calcular la duración
    blocks = df_blocks.groupby("Block").agg(
        Entrada=("nTimeReal", "min"),
        Salida=("nTimeReal", "max"),
        Nombre=("Nombre", "first"),        
        ID_Start=("nID", "first"),
        ID_End=("nID", "last"),
        Velocidad=("nSpeed", "min")
    ).reset_index()

    # Calcular la duración de cada bloque
    blocks["Duracion"] = (blocks["Salida"] - blocks["Entrada"]).dt.total_seconds()
    
    blocks_fil = blocks[blocks["Nombre"] != 'fuera_lugar']
    cant_paradas = len(blocks_fil)

    #Tiempo en Paradas
    duracion_total_seg = blocks_fil["Duracion"].sum()
    duracion_par = str(datetime.timedelta(seconds=int(duracion_total_seg)))

    titulo_col_paradas = 'Paradas'
    strChofer = primer_reg['Chofer'] if primer_reg['Chofer'] else '-'
    df_resumen = pd.DataFrame({'Obra':[obra],'Patente': [primer_reg['Patente']], 'Chofer': [strChofer], 'Inicio Jornada':[primer_reg['nTimeReal']], 'Fin de Jornada':[ultimo_reg['nTimeReal']], 'Duración Jornada': [duracion], titulo_col_paradas:[cant_paradas], 'Tiempo en Paradas':[duracion_par], 'Distancia Recorrida (Km)':[round(((df_datos_jornada["Distancia"].sum())/1000),2)]})
    return df_resumen

