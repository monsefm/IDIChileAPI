import os
from control_tablas.obra_params import *
#from control_tablas.jornadas import *
from control_tablas.shape_lista import *
#from control_tablas.tipo_parada import *
from control_tablas.Newutils import *
from control_tablas.models import *
from control_gambd.models import *
from control_tablas.functions_bdNew import *

import pytz
import pandas as pd
import geopandas as gpd
from shapely.geometry import Point, LineString
from django.http import JsonResponse, HttpResponse
from pathlib import Path
from geopy.distance import geodesic
import folium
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
from django.db.models import Max
from datetime import datetime, timedelta
import glob
from concurrent.futures import ProcessPoolExecutor
from openpyxl import Workbook
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.styles import Font
from openpyxl.worksheet.hyperlink import Hyperlink




def obtenerDatosInterseccionN(df_datos,nombre_shape, epsg):
    print(f"obtenerDataInterseccionN")
    
    if df_datos.empty:
        return ({"response": pd.DataFrame()}) 

    dir_shapes = f"E:/Data/General Shapes/{nombre_shape}"
    gdf_datos_327 = df_datos.copy() 
    
    #print(gdf_datos_327['geometry'])  
    #shp_path_datos = os.path.join('media', f"shp_datos_trabajo.shp")
    #gdf_datos_327.to_file(shp_path_datos, driver="ESRI Shapefile")
   
    #try:
    gdf_visitas = gpd.read_file(dir_shapes)
    gdf_visitas = gdf_visitas.set_geometry('geometry')
    gdf_visitas = gdf_visitas.to_crs(f"EPSG:{epsg}")

    #Crear buffer
    #buffer_distance = 20 #metros
    # Realizar la unión espacial utilizando el buffer (intersección con el buffer)
    #gdf_visitas['geometry'] = gdf_visitas.buffer(buffer_distance, resolution=50)   
    #gdf_visitas = gdf_visitas.set_geometry('geometry_buffer')

    #Crear buffer V2
    # Aplicar buffer
    width = 20  # Ancho del buffer en metros (porque EPSG:32719 usa unidades métricas)
    quadsegs = 20  # Número de segmentos para aproximar curvas
    polyshape_buffer = aplicarBuffer(gdf_visitas, width, quadsegs)

    #shp_path = os.path.join('media', f"new_buffer.shp")
    #polyshape_buffer.to_file(shp_path, driver="ESRI Shapefile")

    '''clipping = gdf_datos_327.geometry.apply(lambda x: gdf_visitas.geometry.contains(x).any())

    # Filtrar las características contenidas
    joined = gdf_datos_327[clipping]

    # Guardar el resultado en un nuevo shapefile
    output_path = os.path.join('media', f"clipped_features.shp") 
    joined.to_file(output_path)'''
   
   
    #Union espacial entre geodataframes
    gdf_datos_327['Fecha_txt'] = gdf_datos_327['Fecha'].dt.strftime('%Y-%m-%d %H:%M:%S')
    #Union espacial entre geodataframes
    joined = gpd.overlay(gdf_datos_327, polyshape_buffer, how='intersection', keep_geom_type=True) 
    #joined2 = gpd.sjoin(gdf_datos_327, polyshape_buffer, how='left', predicate='within') 
    #joined3 = gpd.sjoin(gdf_datos_327, polyshape_buffer, how='inner', predicate='intersects') 
    #joined4 = gpd.sjoin(gdf_datos_327, polyshape_buffer, how='inner', predicate='within') 
    #joined5 = gpd.sjoin(gdf_datos_327, polyshape_buffer, how='left', predicate='intersects') 
    #joined['Nombre'] = joined['Nombre'].fillna('fuera_lugar')

    '''shp_path2 = os.path.join('media', f"overlay.shp")
    shp_path3 = os.path.join('media', f"sjoin_lw.shp")
    shp_path4 = os.path.join('media', f"sjoin_ii.shp")
    shp_path5 = os.path.join('media', f"sjoin_iw.shp")
    shp_path6 = os.path.join('media', f"sjoin_lw.shp")
    gdf_visitas.to_file(shp_path, driver="ESRI Shapefile")

    joined.to_file(shp_path2, driver="ESRI Shapefile")
    joined2.to_file(shp_path3, driver="ESRI Shapefile")
    joined3.to_file(shp_path4, driver="ESRI Shapefile")
    joined4.to_file(shp_path5, driver="ESRI Shapefile")
    joined5.to_file(shp_path6, driver="ESRI Shapefile")'''
    #print(joined.columns)
    #En cao de joind Vacío - Aqui se aplica Modulo de Rodigo
    #if joined.empty:
    #   procesamientoML()
    #
    #Eliminar filas repetidas
    joined_unique = joined.drop_duplicates(subset=["nID"])
    #Dataframe resultante 
    result = joined_unique[['ID_dato','Patente','nID', 'strTEID', 'Uso', 'NumFecha','Nombre', 'Fecha', 'Fecha2','Chofer', 'Modelo','Velocidad', 'GPS', 'Estado','dbLon','dbLat' ,'geometry']]        
        
    # Eliminar el shapefile y archivos asociados
    '''shp_base = os.path.splitext(shp_path)[0]
    for file in glob.glob(f"{shp_base}.*"):
        os.remove(file)'''    
    return result

def obtenerRepVisitas(df_datos, lista_patente):
    print(f'procesarVisitas')
    if df_datos.empty:
        return pd.DataFrame()    
    
    df_unique = df_datos.loc[df_datos['nID'] >= 0]
    #df_unique = df_datos.drop_duplicates(subset=['Fecha'])
    grouped_data = df_unique.groupby('Patente')

    #Revision de patentes existentes
    patentes_grouped = set(grouped_data.groups.keys())

    # Patentes que faltan y sus posiciones en lista_patente
    patentes_faltantes = [
        (index, patente) for index, patente in enumerate(lista_patente) 
        if patente not in patentes_grouped
    ]

    df_visita = pd.DataFrame()

    for index, group_df in grouped_data:        
        df_blocksD = group_df.copy() 
        if len(df_blocksD) == 1:
            df_resp = pd.DataFrame({"Patente": df_blocksD["Patente"], "ID_Start": df_blocksD["nID"], "ID_End": df_blocksD["nID"], "Entrada": pd.NaT, "Salida": pd.NaT, "Duración": pd.NaT, "Nombre": df_blocksD["Nombre"], "Distancia Recorrida (kilometros)":0})
            df_resp["Entrada"] = df_resp["Entrada"].fillna("-")
            df_resp["Salida"] = df_resp["Salida"].fillna("-")
            df_visita = pd.concat([df_visita, df_resp], ignore_index=True)
        else:        
            df_blocksD["BlockD"] = (group_df["nID"].diff() != 1).cumsum()

            if 'BlockD' not in df_blocksD.columns:
                raise KeyError("La columna 'BlockD' no se creó correctamente.")
            
            # Proceso para obtener visitas
            blocks = df_blocksD.groupby("BlockD").agg(
                Patente=('Patente', "first"),
                Entrada=("Fecha", "min"),
                Salida=("Fecha", "max"),
                Nombre=("Nombre", 'first'),             
                ID_Start=("nID", "first"),
                ID_End=("nID", "last"),
                Velocidad=('Velocidad', "min"),
                Chofer=('Chofer',"first")
            ).reset_index()

            # Calcular la duración de cada bloque
            blocks["Duracion_segs"] = (blocks["Salida"] - blocks["Entrada"]).dt.total_seconds()
            blocks["Duración"] = blocks['Duracion_segs'].apply(lambda x: str(timedelta(seconds=int(x))))

            # Obtener primer y último registro
            primer_reg = df_blocksD.iloc[0]
            ultimo_reg = df_blocksD.iloc[-1]

            blocks = blocks[blocks["ID_Start"] != blocks["ID_End"]] 
            #Validacion de primer y ultimo registro
            if blocks.loc[blocks.index[0], "ID_Start"] == primer_reg["nID"]: 
                blocks.loc[blocks.index[0], "Entrada"] = pd.NaT
                blocks["Entrada"] = blocks["Entrada"].fillna("-")            
                
            if blocks.loc[blocks.index[-1], "ID_End"] == ultimo_reg["nID"]:       
                blocks.loc[blocks.index[-1], "Salida"] = pd.NaT
                blocks["Salida"] = blocks["Salida"].fillna("-")

            blocks = blocks[blocks["Duracion_segs"] > 180]
            
            #CAlculo Distancia   
            distancias = calcularDistancia(blocks,df_unique)

            blocks["Distancia Recorrida (kilometros)"] = distancias
            blocks["Distancia Recorrida (kilometros)"] = blocks["Distancia Recorrida (kilometros)"]/1000
            df_visita = pd.concat([df_visita, blocks], ignore_index=True)
    
    #Si no hay patente en los blocks se debe agregar la información  vacia al dataframe
    #print(patentes_faltantes)
    #if len(patentes_faltantes) > 0:
    #    for paf in patentes_faltantes:
    #        df_faltante = pd.DataFrame({"Patente": paf, "ID_Start": 0, "ID_End": 0, "Entrada": pd.NaT, "Salida": pd.NaT, "Duración": pd.NaT, "Nombre": "-", "Distancia Recorrida (kilometros)":0})
    #        df_faltante["Entrada"] = df_faltante["Entrada"].fillna("-")
    #        df_faltante["Salida"] = df_faltante["Salida"].fillna("-")
    #        df_visita = pd.concat([df_visita, df_faltante], ignore_index=True)
    df_visita = df_visita.dropna(subset=["Patente"])
    df_visita['ID'] = range(1, len(df_visita) + 1)
    df_visita = df_visita[['ID', 'Patente', 'Chofer', "Entrada", "Salida", "Duración", 'Nombre', "Distancia Recorrida (kilometros)"]]
    
    
    return df_visita

def obtenerRepDetencion(df_datos, mins,epsg):          
    print('obtenerRepDetencion')       
    segsD = int(mins) * 60
    
    df_unique = df_datos.loc[df_datos['nID'] >= 0]
    #df_unique = df_datos.drop_duplicates(subset=['Fecha'])
    df_datos_v0 = df_unique[df_unique['Velocidad'] == 0]
    grouped_data = df_datos_v0.groupby('Patente')

    df_detencion = pd.DataFrame()

    for patente, group_df in grouped_data:
        
        df_blocksD = group_df.copy() 
        df_blocksD["BlockD"] = (group_df["nID"].diff() != 1).cumsum()

        if 'BlockD' not in df_blocksD.columns:
            raise KeyError("La columna 'BlockD' no se creó correctamente.")
        
        # Proceso para obtener detención de vehículos
        blocksD = df_blocksD.groupby("BlockD").agg(
            Patente=('Patente', "first"),
            Inicio=("Fecha", "min"),
            Fin=("Fecha", "max"),             
            ID_Start=("nID", "first"),
            ID_End=("nID", "last"),
            Velocidad=('Velocidad', "max")
        ).reset_index()

        # Generación de columna Ubicación        
        blocksD["Ubicación"] = blocksD.apply(lambda row: calcularCentroideN(row, df_unique, epsg), axis=1)
        
        # Calcular la duración de cada bloque
        blocksD["Duración_segs"] = (blocksD["Fin"] - blocksD["Inicio"]).dt.total_seconds()   
        
        #blocksD_fil = blocksD[blocksD["ID_Start"] != blocksD["ID_End"]]
        
        blocksD_fil = blocksD[blocksD["Duración_segs"] > segsD]
        
        blocksD_fil.loc[:, "Duración"] = blocksD_fil["Duración_segs"].apply(
            lambda x: str(timedelta(seconds=int(x)))
        )
        df_detencion = pd.concat([df_detencion, blocksD_fil], ignore_index=True)
    
    df_detencion['ID'] = range(1, len(df_detencion) + 1)
    df_detencion = df_detencion[['ID', 'Patente', "Inicio", "Fin", "Duración", "Ubicación"]]
    return df_detencion
    


def obtenerRepExceso(df_datos, uso_vehiculo):
    print('obtenerRepExceso')
    
    auto_lento = ("TOLVA","ALJIBE","BASURA","TOLVA / ALJIBE", "ALJIBE 15 M3", 
    "MOVIMIENTO TIERRA", "RIEGO", "TRASLADO PERSONAL", "RIEGO - CAPATAZ", 
    "ALJIBE 04", "TRANSPORTE","TRANSP. PERSONAL", "ALJIBE 10 M3", "COMPACTADOR", "AMPLIROLL")
   
    df_unique = df_datos.loc[df_datos['nID'] >= 0]
    #df_unique = df_datos.drop_duplicates(subset=['Fecha'])
    df_filtrado = None

    if uso_vehiculo in auto_lento:
        df_filtrado = df_unique[df_unique['Velocidad'] > 95]
    else:
        df_filtrado = df_unique[df_unique['Velocidad'] > 125]
    
    if df_filtrado.empty:
        return pd.DataFrame(columns=['ID', 'Patente', "Fecha", "Velocidad", "Modelo", "Ubicación"])

    
    df_filtrado["Ubicación"] = df_filtrado.apply(lambda row: generarURLN(row), axis=1)
    grouped_data = df_filtrado.groupby('Patente')
    df_exceso = pd.DataFrame()

    for patente, group_df in grouped_data:
        group_sorted = group_df.sort_values(by=['NumFecha'], ascending=[True]) 
        df_exceso = pd.concat([df_exceso, group_sorted], ignore_index=True)    
    
    df_exceso['ID'] = range(1, len(df_exceso) + 1)
    df_exceso = df_exceso[['ID', 'Patente', "Fecha", "Velocidad", "Modelo", "Ubicación"]]
    return df_exceso


def obtenerRepResumen(df_visitas, lista_patente, tipo_parada, var_parada): 
    print('obtenerRepResumen')
    df_resumen = pd.DataFrame(columns=["Patente", "Chofer", "Inicio Jornada", "Fin Jornada", "Duración Jornada", tipo_parada, "Tiempo en Paradas", "Distancia Recorrida (Km)"])
    
    for patente in lista_patente:
        df_resumen.loc[len(df_resumen)] = [patente, "-", pd.NaT, pd.NaT, pd.NaT, "-", pd.NaT, round(0,2)]               
    
    df_resumen["Inicio Jornada"] = df_resumen["Inicio Jornada"].fillna("-")
    df_resumen["Fin Jornada"] = df_resumen["Fin Jornada"].fillna("-")
    df_resumen["Duración Jornada"] = df_resumen["Duración Jornada"].fillna("00:00:00")
    df_resumen["Tiempo en Paradas"] = df_resumen["Tiempo en Paradas"].fillna("00:00:00")
    
    if df_visitas.empty:
        return df_resumen
    
    grouped_data = df_visitas.groupby('Patente')
    
    for patente, group_df in grouped_data:
        group_df = group_df.copy() 

        primer_reg = group_df.iloc[0]
        t_inicio = primer_reg["Salida"] if pd.notnull(primer_reg["Salida"]) else None

        ultimo_reg = group_df.iloc[-1]
        t_final = ultimo_reg["Entrada"] if pd.notnull(ultimo_reg["Entrada"]) else None
    
        #Calculo Duracion de Jornada
        duracion_jornada = pd.Timedelta(0)

        print(f"{t_inicio} and {t_final}")
        if t_inicio and t_final and t_inicio != '-' and t_final != '-':
            duracion_jornada = pd.to_datetime(t_final) - pd.to_datetime(t_inicio)
        
        duracionJornada = str(duracion_jornada).split()[2] if isinstance(duracion_jornada, pd.Timedelta) else "00:00:00"
        
        #Distancia Total
        distancia_total = group_df["Distancia Recorrida (kilometros)"].sum() / 1000

        #Obtencion de Paradas de interes
        group_df["Duración"] = pd.to_timedelta(group_df["Duración"])
        colNombre = group_df[group_df["Nombre"].str.contains(var_parada, na=False)]
        cant_paradas = len(colNombre)
        tiempo_paradas = colNombre["Duración"].sum()
        tiempoParada = str(tiempo_paradas).split()[2] if isinstance(tiempo_paradas, pd.Timedelta) else "00:00:00"
        
        df_resumen.loc[df_resumen["Patente"] == patente, "Inicio Jornada"] = primer_reg['Chofer'] 
        df_resumen.loc[df_resumen["Patente"] == patente, "Inicio Jornada"] = t_inicio
        df_resumen.loc[df_resumen["Patente"] == patente, "Fin Jornada"] = t_final
        df_resumen.loc[df_resumen["Patente"] == patente, "Duración Jornada"] = duracionJornada
        df_resumen.loc[df_resumen["Patente"] == patente, tipo_parada] = cant_paradas         
        df_resumen.loc[df_resumen["Patente"] == patente, "Tiempo en Paradas"] = tiempoParada
        df_resumen.loc[df_resumen["Patente"] == patente, "Distancia Recorrida (Km)"] = round(distancia_total, 2)


    return df_resumen    

 
   

def generarMapaRutasN(df_datos, patente, empresa, obra, uso_vehiculo, fechaInicio):
    print('generarMapaRutas')
    
    if len(df_datos) == 0:
        return ({"response": False, "message": 'No hay datos'})
    
    nombre_mapa = f"{patente}_{obra}_{fechaInicio}.html"
    
    #Filtrar puntos Lejanos
    d_filtrados = delpuntosLejanosN(df_datos, 20)
    if d_filtrados.empty:
        return {"response": False, "message": "No hay datos después del filtrado."}
    
    d_filtrados['geometry_4326'] = d_filtrados.to_crs(epsg=4326)['geometry']

    # Validación de geometrías después del filtrado
    if not all(d_filtrados.is_valid):
        return {"response": False, "message": "Geometrías no válidas después del filtrado."}
     
    geoseries = d_filtrados['geometry_4326']
     
    line = None
    if len(geoseries) > 1:
        line = LineString(geoseries)
     
    bounds = d_filtrados['geometry_4326'].total_bounds

    minx, miny, maxx, maxy = bounds 
    m = folium.Map(
                    zoom_start=20,
                    zoom_control=False,
                    scrollWheelZoom=False
                    )
    m.fit_bounds([[miny, minx], [maxy, maxx]])
    # Agregar la línea al mapa
    if line:
        folium.PolyLine(
            locations=[(point[1], point[0]) for point in line.coords],
            color="blue",
            weight=1.5,
            opacity=0.9
        ).add_to(m)
    
    # Obtener la primera geometría
    first_geom = geoseries.geometry.iloc[0]

    # Obtener la última geometría
    last_geom = geoseries.geometry.iloc[-1]
    folium.CircleMarker(location=[first_geom.y,first_geom.x],
                                radius=2,
                                popup="Inicio",
                                color='green',
                                fill=True,
                                fill_opacity=1,
                                fill_color='red').add_to(m)
    folium.CircleMarker(location=[last_geom.y,last_geom.x],
                                radius=2,
                                popup="Final",
                                color='red',
                                fill=True,
                                fill_opacity=0,
                                fill_color='red').add_to(m)
    
    html_path = os.path.join('media', nombre_mapa)
    m.save(html_path)    
 
    # Configuración de Selenium para tomar captura de pantalla
    chrome_options = webdriver.ChromeOptions()
    chrome_options.add_argument('--headless')
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    chrome_options.add_argument('--disable-gpu')
    #chrome_options.add_argument('--disable-software-rasterizer')
    
    # Iniciar el navegador
    driver = webdriver.Chrome(options=chrome_options)

    try:
        # Cargar el archivo HTML en el navegador
        driver.get(f"file://{os.path.abspath(html_path)}")

        # Esperar un momento para asegurar que el mapa se cargue completamente        
        WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.CLASS_NAME, "leaflet-container"))
        )
        print("El mapa se cargó completamente.")

        # Dimensiones de la ventana      
        driver.set_window_size(1084*1.2, 1084*1.2)

        # Guardar la captura de pantalla como archivo PNG
        png_path = os.path.join('media', f"{patente}_{obra}_{fechaInicio}.png")
        driver.save_screenshot(png_path)

        texto_superior = (
        f"Mapa de Ruta - {patente} [{fechaInicio}]\n"
        f"Empresa: {empresa}\n"
        f"Obra: {obra}\n"
        f"Uso del vehículo: {shape_lista[uso_vehiculo]}\n"
        f"Punto inicial:\n"
        f"Punto final:"
        )
        font_path = r"C:\Windows\Fonts\arial.ttf"
        agregarLeyendaN(png_path, texto_superior, font_path, 15)
    
    except Exception as e:
        return ({"response": False, "message": str(e)})

    finally:
        driver.quit()

    # Eliminar el archivo HTML original
    if os.path.exists(html_path):
        os.remove(html_path)

    print(f"Mapa guardado como {png_path} y archivo HTML eliminado.")
    return ({"response": True, 'path': png_path})


def generarExcel(fechaInicio, nombre_excel, special_word, df_resumen, df_visitas, df_detencion, df_exceso):
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="{nombre_excel}.xlsx"'

    if 'datetime64[ns, UTC]' in df_resumen.dtypes.values:
        df_resumen = df_resumen.copy()
        for col in df_resumen.select_dtypes(include=['datetime64[ns, UTC]']):
            df_resumen[col] = df_resumen[col].dt.tz_localize(None)
    
    if 'datetime64[ns, UTC]' in df_visitas.dtypes.values:
        df_visitas = df_visitas.copy()
        for col in df_visitas.select_dtypes(include=['datetime64[ns, UTC]']):
            df_visitas[col] = df_visitas[col].dt.tz_localize(None)
    
    if 'datetime64[ns, UTC]' in df_detencion.dtypes.values:
        df_detencion = df_detencion.copy()
        for col in df_detencion.select_dtypes(include=['datetime64[ns, UTC]']):
            df_detencion[col] = df_detencion[col].dt.tz_localize(None)
    
    if 'datetime64[ns, UTC]' in df_exceso.dtypes.values:
        df_exceso = df_exceso.copy()
        for col in df_exceso.select_dtypes(include=['datetime64[ns, UTC]']):
            df_exceso[col] = df_exceso[col].dt.tz_localize(None)

    with pd.ExcelWriter(response, engine='openpyxl') as writer:
        #Primera Hoja
        nombre_hoja1 = f"Resumen {fechaInicio}"
        df_resumen.to_excel(writer, index=False, sheet_name=nombre_hoja1)

        #Segunda Hoja
        nombre_hoja2 = f"{special_word} {fechaInicio}"
        df_visitas.to_excel(writer, index=False, sheet_name=nombre_hoja2)

        #Tercera Hoja
        nombre_hoja3 = f"Detencion {fechaInicio}"
        df_detencion.to_excel(writer, index=False, sheet_name=nombre_hoja3)

        # Convertir las URLs en hipervínculos en la hoja 3
        workbook = writer.book
        sheet_hoja3  = workbook[nombre_hoja3]
        if not df_detencion.empty:
            for row_idx, row in enumerate(dataframe_to_rows(df_detencion, index=False, header=True)):
                if row_idx == 0:  # Saltar encabezados
                    continue
                # Columna 'Ubicación' (índice 5, ya que es la sexta columna)
                url_cell = sheet_hoja3.cell(row=row_idx + 1, column=6)  # Agregar +1 porque Excel es 1-indexado
                url = url_cell.value
                if url:
                    # Configurar la celda como hipervínculo
                    url_cell.hyperlink = url
                    url_cell.value = url  # Texto a mostrar en la celda
                    url_cell.font = Font(color="0000FF", underline="single")
        
        #Cuarta Hoja
        nombre_hoja4 = f"Exceso_Velocidad {fechaInicio}"
        df_exceso.to_excel(writer, index=False, sheet_name=nombre_hoja4)

        if not df_exceso.empty:
            #Convertir a vínculo columna de hoja4                
            sheet_hoja4 = workbook[nombre_hoja4]
            for row_idx, row in enumerate(dataframe_to_rows(df_exceso, index=False, header=True)):
                if row_idx == 0:  # Saltar encabezados
                    continue
                # Ajusta el índice de la columna que contiene las URLs (en este caso, se asume la sexta columna)
                url_cell = sheet_hoja4.cell(row=row_idx + 1, column=6)  # Cambiar el índice de columna si es necesario
                url = url_cell.value
                if url:
                    # Configurar la celda como hipervínculo
                    url_cell.hyperlink = url
                    url_cell.value = url  # Texto a mostrar en la celda
                    url_cell.font = Font(color="0000FF", underline="single")
    
    return response
    

