import os
from control_tablas.obra_params import *
#from control_tablas.jornadas import *
from control_tablas.shape_lista import *
#from control_tablas.tipo_parada import *
from control_tablas.models import *
from control_gambd.models import *
import pytz
import pandas as pd
import geopandas as gpd
from shapely.geometry import Point, LineString, MultiPoint
from django.http import JsonResponse, HttpResponse
from pathlib import Path
from geopy.distance import geodesic
import folium
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
#import time
from PIL import Image, ImageDraw, ImageFont
from django.core.mail import EmailMessage
from django.conf import settings
from django.core.files import File
from io import BytesIO
from django.db.models import Max
from datetime import datetime, timedelta, timezone, time
from django.db import connections
from urllib.parse import urlparse, parse_qs
#from control_tablas.functions_bdNew import guardarLogDB

def validarInputs(obra, empresa, uso, fechaInicio, fechaFinal):
    if not all([obra, empresa, uso, fechaInicio, fechaFinal]):
        return({'status': 'error', 'mensaje': "Los parámetros Empresa, Obra, Uso del vehículo, Fecha inicio y Fecha final son obligatorios."})
    try:
        datetime.strptime(fechaInicio, "%Y-%m-%d")
        datetime.strptime(fechaFinal, "%Y-%m-%d")
    except ValueError:
        return({'status': 'error', 'mensaje': 'Las fechas deben estar en formato YYYY-MM-DD'})

    return {'status': 'success', 'mensaje': 'Parámetros válidos'}
       
    
    
def procesarFechaN(obra, uso_vehiculo, fechaInicio, fechaFinal):
    f_inicio = datetime.strptime(fechaInicio, '%Y-%m-%d').date() 
    f_final = datetime.strptime(fechaFinal, '%Y-%m-%d').date() 
    
    print(f"Fecha i: {f_inicio} y Fecha f: {f_final}")

    hora_inicio_str = obra_params[obra.upper()][uso_vehiculo.upper()]['jornada'][0]
    hora_final_str = obra_params[obra.upper()][uso_vehiculo.upper()]['jornada'][1]

    hora_inicio = datetime.strptime(hora_inicio_str, "%H:%M:%S").time()
    hora_final = datetime.strptime(hora_final_str, "%H:%M:%S").time()

    fechaInicio_full = datetime.combine(f_inicio, hora_inicio)
    fechaFinal_full = datetime.combine(f_final, hora_final)

    print(f"Fecha i full: {fechaInicio_full} y Fecha f full: {fechaFinal_full}")

    tizone = pytz.timezone("Etc/GMT+3") 
    fi = tizone.localize(fechaInicio_full)
    fe = tizone.localize(fechaFinal_full)
    
    return [int(fi.timestamp()), int(fe.timestamp()),fechaInicio_full,fechaFinal_full]


def procesarTablaN(strTEID, inicio_num, final_num, IDObra, idEmpresa):
    #from datetime import timedelta
    #import time
    nombre_tabla = f'Track_{strTEID}'    
    if not nombre_tabla.isidentifier():
        return None  # Saltar tablas con nombres inválidos

    columnas = [
        "nID", "strTEID", "nTime", "dbLon", "dbLat", "nSpeed",
        "nGPSSignal", "nCarState"
    ]
    
    #query = f"SELECT nID, strTEID, nTime, dbLon, dbLat, nSpeed, nGPSSignal, nCarState FROM [GPSDB].[dbo].[{nombre_tabla}] WHERE nTime > {inicio_num} AND nTime < {final_num} ORDER BY nID ASC;"
    query = f"""SELECT nID, strTEID, nTime, dbLon, dbLat, nSpeed, nGPSSignal, nCarState FROM [GPSDB].[dbo].[{nombre_tabla}] WHERE nTime > {inicio_num} AND nTime < {final_num} ORDER BY nID ASC;"""
    with connections['secondary'].cursor() as cursor:

        #print(query)
        cursor.execute(query)
        filas = cursor.fetchall()
        if filas:
            df = pd.DataFrame(filas, columns=columnas)
        else:
            df = pd.DataFrame()
        return df, nombre_tabla
            
    return None


def procesarDatosTrabajo(df_full_data, vcorte):
    print('procesarDatosTrabajo')
    #Limpieza de chofer y creacion de columna fecha con formato real
    #df_full_data.loc[:, 'nTimeReal'] = df_full_data['nTime'].apply(lambda x: convertirnTime(x, 'Etc/GMT+3'))
    df_full_data['nTimeReal'] = pd.to_datetime(df_full_data['nTime'], unit='s') 
    df_full_data['nTimeReal'] = df_full_data['nTimeReal'] - pd.to_timedelta(3, unit='hours') 

    #df_full_data['strInfo'] = df_full_data['strInfo'].apply(lambda x: limpiarChoferN(x))
    #Filtrar señal de GPS invalida
    df_full_data = df_full_data[~((df_full_data['nCarState'].isin([0, 2176])) & (df_full_data['nSpeed'] > 1))]
    
    # Fecha2: Cambiar la fecha para el primer y último registro dentro de cada patente
    df_full_data['Fecha2'] = df_full_data['nTimeReal']

    df_full_data = df_full_data.groupby('strCarNum').apply(duplicarRegistros).reset_index(drop=True)
    # Modificar el ID y la Fecha2 según las reglas
    df_full_data['ID_dato'] = df_full_data.groupby('strCarNum').cumcount() + 1  # Nuevo ID basado en el orden dentro del grupo

    df_full_data.rename(columns={
        'strCarNum': 'Patente',        
        'strOwnerAddress': 'Uso',
        'nTime': 'NumFecha',
        'nTimeReal': 'Fecha',        
        'strInfo': 'Chofer',
        'strRemark': 'Modelo',
        'nSpeed': 'Velocidad',
        'nGPSSignal': 'GPS',
        'nCarState': 'Estado'       
    }, inplace=True)        

    #print(df_full_data.columns)
    # Filtrar los registros basados en velocidad (vcorte es un valor definido previamente)
    return (df_full_data, df_full_data[df_full_data['Velocidad'] < vcorte])


def convertirnTime(unix_time, tzone):
    utc_time = datetime.fromtimestamp(unix_time, timezone.utc)
    currentTZ = pytz.timezone(tzone)
    return utc_time.astimezone(currentTZ)


def duplicarRegistros(grupo):
    #print('duplicarRegistros')
    # Duplicar el primer registro
    primeros = grupo.iloc[0].copy()
    primeros['nID'] = -primeros['nID']
    primeros['Fecha2'] = primeros['Fecha2'].replace(hour=0, minute=0, second=1)
    primeros['nSpeed'] = 0
    primeros['nCarState'] = 0

    # Duplicar el último registro
    ultimos = grupo.iloc[-1].copy()
    ultimos['nID'] = -ultimos['nID']
    ultimos['Fecha2'] = ultimos['Fecha2'].replace(hour=23, minute=59, second=59)
    ultimos['nSpeed'] = 0
    ultimos['nCarState'] = 0

    # Concatenar los duplicados al grupo original
    grupo = pd.concat([pd.DataFrame([primeros]), grupo, pd.DataFrame([ultimos])], ignore_index=True)

    return grupo


def delpuntosLejanosN(gdf_datos, max_km=20):  
    # Crear una lista para almacenar los índices que cumplen con la distancia
    indices_validos = [0]  # Siempre incluimos el primer punto

    # Iterar sobre los puntos y calcular la distancia al siguiente
    for i in range(1, len(gdf_datos)):
        # Coordenadas del punto actual y el anterior        
        prev_point = gdf_datos.geometry.iloc[i - 1]
        current_point = gdf_datos.geometry.iloc[i]

        # Calcular la distancia geodésica        
        distancia = prev_point.distance(current_point)
        
        # Si la distancia es menor o igual al máximo permitido, incluir el índice
        if distancia <= (max_km) * 1000 and gdf_datos['Velocidad'].iloc[i] > 0:
            indices_validos.append(i)

    # Filtrar el GeoDataFrame con los índices válidos
    return gdf_datos.iloc[indices_validos]


def agregarLeyendaN(imagen_path, texto, font_path, font_size=14, margen_rec=10):
    try:
        # Abre la imagen generada
        with Image.open(imagen_path) as img:
            draw = ImageDraw.Draw(img)

            # Define la fuente con la ruta de la fuente especificada
            font = ImageFont.truetype(font_path, font_size)

            # Obtiene el tamaño de la imagen
            img_width, img_height = img.size

            # Calcula el tamaño del texto usando textbbox
            bbox = draw.textbbox((0, 0), texto, font=font)
            texto_width = bbox[2] - bbox[0]
            texto_height = bbox[3] - bbox[1]

            # Calcula la posición del texto para la esquina superior izquierda
            margin = 15  # Añadir un margen adicional
            x = margin
            y = margin

            # Calcula la posición y tamaño del rectángulo con margen adicional
            rect_x1, rect_y1 = x - margen_rec, y - margen_rec
            rect_x2, rect_y2 = x + texto_width + margen_rec, y + texto_height + margen_rec

            # Dibuja un fondo para el texto con margen
            draw.rectangle([(rect_x1, rect_y1), (rect_x2, rect_y2)], fill="white", outline="black")

            # Escribe el texto en la imagen
            draw.text((x, y), texto, font=font, fill="black")

            # Dibuja las elipses (círculos) después de las etiquetas de "Punto inicial" y "Punto final"
            # Calcula las posiciones de los puntos
            punto_inicial_pos = (x + 95, y + font_size * 5.4)  # Ajusta la posición del primer círculo
            punto_final_pos = (x + 95, y + font_size * 6.6)  # Ajusta la posición del segundo círculo

            # Dibuja círculos de colores para los puntos
            draw.ellipse((punto_inicial_pos[0] - 5, punto_inicial_pos[1] - 5, punto_inicial_pos[0] + 5, punto_inicial_pos[1] + 5), fill="green")
            draw.ellipse((punto_final_pos[0] - 5, punto_final_pos[1] - 5, punto_final_pos[0] + 5, punto_final_pos[1] + 5), fill="red")

            # Guarda la imagen actualizada
            img.save(imagen_path)
        print(f"Texto agregado a la imagen: {imagen_path}")
    except Exception as e:
        print(f"Error al agregar texto a la imagen: {e}")
        

def enviarMailN(contenido_excel, path_map, empresa, obra, fechaInicio, nombre_excel, uso_vehiculo,special_word):
    print(f"enviarMail")
    try:
        subject = f"Reporte {empresa} - {obra} - {special_word} [{fechaInicio}]"
        message = f"Estimado\nSe adjunta el informe de la obra {obra} de la fecha {fechaInicio}. Adicionalmente se envían los mapas de rutas de los vehículos involucrados.\n\nAtte Soporte"
        from_email = settings.EMAIL_HOST_USER
        to_list = ['monse.fm@gmail.com', 'rdgo.villegas@gmail.com', "jorge@idichile.com", "diego@idichile.com", "andrea@idichile.com"] #"jorge@idichile.com"
        #to_list = ['monse.fm@gmail.com', 'rdgo.villegas@gmail.com']
        #to_list_s = ["bcarvajal@altojardin.cl","cbrito@altojardin.cl","dleal@altojardin.cl","scastellaro@altojardin.cl"]
        cc_list = []
        
        #to_list_f = to_list
        #to_list_f = to_list + to_list_s
        #if uso_vehiculo.upper() == 'ALJIBE':
            #cc_list = ["jorge@idichile.com","cjara@altojardin.cl"]
        
        #cc_list = list(Colaborador.objects.using('secondary').filter(Q(activo=True) & Q(cargo='Administrador de Obra')).values_list('mail', flat=True))
        
        
        email = EmailMessage(subject, message, from_email, to_list, cc=cc_list)

        # Adjuntar el archivo Excel
        excel_file = BytesIO(contenido_excel)
        email.attach(f'{nombre_excel}.xlsx', excel_file.read(), 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        
        # Adjuntar las imágenes
        for image_path in path_map:
            with open(image_path, 'rb') as img_file:
                email.attach(os.path.basename(image_path), img_file.read(), 'image/png')

        # Enviar el correo
        email.send(fail_silently=False)

        return({'status': 'success', 'mensaje': 'Correo enviado con éxito.'})
    
    except Exception as e:
            print(f"Error al enviar correo: {e}")
            return ({'status': 'error', 'mensaje': f'Error: {str(e)}'})
    
def enviarErrorMailN(empresa, obra, fechaInicio, uso_vehiculo,message):
    print(f"enviarErrorMail")
    try:
        subject = f"[ERROR] Reporte {empresa} - {obra} - {uso_vehiculo} [{fechaInicio}]"
        message = f"Estimado Soporte\nSe informa que tienes los siguientes errores en la obra {obra} de la fecha {fechaInicio}: {message}."
        from_email = settings.EMAIL_HOST_USER
        to_list = ['monse.fm@gmail.com', 'rdgo.villegas@gmail.com']

        email = EmailMessage(subject, message, from_email, to_list)
        # Enviar el correo
        email.send()

        return({'status': 'success', 'mensaje': 'Correo enviado con éxito.'})
    
    except Exception as e:
            print(f"Error al enviar correo: {e}")
            return ({'status': 'error', 'mensaje': f'Error: {str(e)}'})

def limpiarChoferN(nombre):
    first_clean = nombre[3:]
    second_clean = first_clean.replace("_ "," ")
    second_clean = first_clean.replace("_"," ")
    last_clean = second_clean.strip()
    return last_clean


def calcularCentroideN(fila, df_datos, epsg):
    
    start_index = df_datos[df_datos['nID'] == fila['ID_Start']].index
    end_index = df_datos[df_datos['nID'] == fila['ID_End']].index

    if start_index.empty or end_index.empty:
        return None

    start_index = start_index[0]
    end_index = end_index[0]
  
    rango_datos = df_datos.loc[start_index:end_index]            
    geom_327 = rango_datos['geometry']     

    multipoint = MultiPoint(list(geom_327))

    # Calcular el centroide en EPSG:32718
    centroide_utm = multipoint.centroid

    # Crear un GeoDataFrame para reproyectar el centroide
    gdf_centroide = gpd.GeoDataFrame([{'geometry': centroide_utm}], crs=f"EPSG:{epsg}")

    # Reproyectar el centroide a EPSG:4326
    gdf_centroide = gdf_centroide.to_crs("EPSG:4326")
    centroide_wgs84 = gdf_centroide.geometry.iloc[0]

    # Construir el enlace de Google Maps
    google_maps_link = f"https://www.google.com/maps?output=html&zoom=4&sensor=false&q={centroide_wgs84.y},{centroide_wgs84.x}"

    return google_maps_link


def generarURLN(fila):
    google_maps_link = f"https://www.google.com/maps?output=html&zoom=4&sensor=false&q={fila['dbLat']},{fila['dbLon']}"
    return google_maps_link

def aplicarBuffer(gdf, width, quadsegs):   
    gdf['geometry'] = gdf['geometry'].apply(
        lambda geom: geom.buffer(width, resolution=quadsegs) if geom is not None else None
    )
    return gdf

def generarGeometryN(df_datos,epsg):
    #EPSG: 4326 (grados) 32718 o 32719(metros) dbLon','dbLat
    #Crear geometria en df_datos
    df_datos.loc[:, 'geometry'] = df_datos.apply(lambda row: Point(row['dbLon'], row['dbLat']), axis=1)
    gdf_datos = gpd.GeoDataFrame(df_datos, geometry='geometry', crs='EPSG:4326')

    gdf_datos_327 = gdf_datos.to_crs(epsg=epsg)
    return gdf_datos_327

def calcularDistancia(blocks, df_unique):
    print('calcularDistancia')
    blocks = blocks.reset_index(drop=True)
    blocks['TempID'] = range(len(blocks))
    
    distancias = [0]
    
    for temp_id in blocks['TempID']:        
        if temp_id == 0:
            continue  # Saltar el primer registro, ya que no tiene punto anterior
        
        # Obtener las filas anteriores y actuales usando TempID
        row_anterior = blocks.loc[blocks['TempID'] == temp_id - 1]
        row_actual = blocks.loc[blocks['TempID'] == temp_id]
        
        # Extraer valores de Salida y Entrada
        t_start = row_anterior['Salida'].values[0]
        t_final = row_actual['Entrada'].values[0]
        #print(f"t_start: {t_start}, t_final: {t_final}")
        
        # Filtrar el rango de datos
        rango_datos = df_unique[(df_unique['Fecha'] >= t_start) & (df_unique['Fecha'] <= t_final)]
        #print(rango_datos)
        
        # Verificar si el rango está vacío
        if rango_datos.empty:
            distancias.append(0)
        else:
            # Calcular la distancia total en el rango
            distancia_total = 0
            for j in range(1, len(rango_datos)):
                geometry_anterior = rango_datos.iloc[j - 1].geometry
                geometry_actual = rango_datos.iloc[j].geometry

                if isinstance(geometry_anterior, Point) and isinstance(geometry_actual, Point):
                    if rango_datos.iloc[j - 1]["Velocidad"] == 0 and rango_datos.iloc[j]["Velocidad"] == 0:
                        distancia_total+= 0
                    else:
                         distancia_total += geometry_anterior.distance(geometry_actual)
            
            distancias.append(round(distancia_total))
    
    return distancias

def extraerCoors(url):
    parse_url = urlparse(url)

    query_params = parse_qs(parse_url.query)
    # Obtener el valor del parámetro 'q'
    coordinates = query_params.get('q', [None])[0]

    # Verificar si se obtuvieron las coordenadas
    if coordinates:
        lat, lon = map(float, coordinates.split(','))
        return lat, lon
    else:
        return None, None
    
def calcularMDuracion(func):
    def wrapper(*args, **kwargs):
        inicio = time.time()
        resultado = func(*args, **kwargs)
        fin = time.time()
        duracion = fin - inicio
        print(f"Duración de {func.__name__}: {duracion:.2f} segundos")
        return resultado, duracion
    return wrapper


def timedelta_a_time(duracion):
    total_seconds = int(duracion.total_seconds())  # Obtener el total de segundos
    hours = total_seconds // 3600                  # Extraer las horas
    minutes = (total_seconds % 3600) // 60         # Extraer los minutos
    seconds = total_seconds % 60                   # Extraer los segundos
    return time(hours, minutes, seconds)


def eliminarMapas(path_map):
    for png in path_map:
        if os.path.exists(png):
            os.remove(png)
    return True