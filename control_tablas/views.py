from django.shortcuts import render, redirect
from rest_framework import viewsets, filters, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
import django_filters.rest_framework
from control_tablas.models import *
from control_tablas.serializers import *
from control_gambd.models import *
from django.db.models import Q, Value, Func, F
from django.db.models.functions import Upper
from django.db import connections
from django.http import JsonResponse, HttpResponse
from urllib.parse import unquote
import pandas as pd
from control_tablas.shape_lista import *
from control_tablas.Newfunctions import *
from control_tablas.Newutils import *
from control_tablas.functions_bdNew import *
from openpyxl import Workbook
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.styles import Font
from openpyxl.worksheet.hyperlink import Hyperlink
from django.core.mail import EmailMessage
from django.conf import settings
from django.core.files import File
from io import BytesIO
from django.template import loader
from concurrent.futures import ThreadPoolExecutor
from itertools import repeat
from rest_framework.decorators import api_view
import requests
import aiohttp
import asyncio


# Create your views here.
class TableCarViewSet(viewsets.ModelViewSet):
    queryset = TableCar.objects.using('secondary').all()
    serializer_class = TableCarSerializer
    filter_backends = [django_filters.rest_framework.DjangoFilterBackend, filters.SearchFilter]

    def get_queryset(self):
        queryset = TableCar.objects.using('secondary').all()
        strGroupName = self.request.query_params.get('strGroupName')
        strTEID = self.request.query_params.get('strTEID')
        if strGroupName:
            queryset = queryset.filter(strGroupName__icontains=strGroupName)
        if strTEID:
            queryset = queryset.filter(strTEID=strTEID)    
        return queryset

#VISTAS TABLAS DINAMICAS Y PROCESO DE REPORTE
class obtenerPaginacion(PageNumberPagination):
    page_size = 500

class obtenerTablasTrack(APIView):
    pagination_class = obtenerPaginacion
    def get(self, request, obra, *args, **kwargs):
        strGroupName = unquote(obra)
        lista_strTEID = TableCar.objects.using('secondary').filter(strGroupName=strGroupName).values_list('strTEID', flat=True)
        df_combinado = pd.DataFrame()

        #PARA EL REPORTE SE DEBE LLAMAR EMPRESA, OBRA, USO DE VEHICULO - EL USO DE VEHICULO SE MUESTRA EN PESTAÑAS DIFERENTES DEL EXCEL
        columnas = [ "nID", "strTEID", "nTime", "dbLon", "dbLat", "nDirection", "nSpeed", "nGSMSignal", "nGPSSignal", "nFuel", "nMileage", "nTemp", "nCarState", "nTEState", "nAlarmState", "strOther" ]
        with connections['secondary'].cursor() as cursor:
            for strTEID in lista_strTEID:
                nombre_tabla = f"Track_{strTEID}"

                if not nombre_tabla.isidentifier():
                    continue

                query = f"SELECT * FROM [GPSDB].[dbo].{nombre_tabla};"
                cursor.execute(query)
                filas = cursor.fetchall()

                if not filas:
                    continue
                                
                tabla_df = pd.DataFrame(filas, columns=columnas) 
                df_combinado = pd.concat([df_combinado, tabla_df], ignore_index=True)             
        response_data = df_combinado.to_dict(orient='records')
        paginator = self.pagination_class()
        resp_paginada = paginator.paginate_queryset(response_data, request)              
        return paginator.get_paginated_response(resp_paginada)


class obtenerReportesN(APIView):
    def get(self, request, *args, **kwargs):
        from datetime import timedelta
        import time
        # Parsea parámetros de entrada de la API
        #Caso Viña Modalidad 1 - uso de vehiculo ALJIBE, COMPACTADOR, SUPERVISION
        obra = request.GET.get('obra', None) #Obra
        empresa = request.GET.get('empresa', None) #Empresa
        uso = request.GET.get('uso', None) #Uso vehículo
        fechaInicio = request.GET.get('f_start', None) #fecha formato yyyy-mm-dd
        fechaFinal = request.GET.get('f_end', None)
        minDetencion = request.GET.get('mins',None)        
        ref_coor = request.GET.get('ref_coor', '')
        vcorte = 60 

        if not minDetencion:
            minDetencion = 5
        
        epsg = 32719
        if ref_coor:
            epsg = 32718                

       
        path_map = []
        idEmpresa=0
        IDObra =0 
        print('pre_query')
        print(obra)
        obra_query = Obra.objects.filter(nombre_obra=obra).first()
        print(obra_query)
        if obra_query:
            IDObra = obra_query.id_obra
        
        logGlobalInicio = time.time()
        try:
            #VALIDACION DE PARAMETROS Y USO DE VEHICULO  
            logVI_i = time.time()         
            response = validarInputs(obra, empresa, uso, fechaInicio, fechaFinal)            
            
            if response['status'] == 'error':
                logVI_f = time.time()
                logVI_d = timedelta(seconds=logVI_f - logVI_i)
                guardarLogDB(idEmpresa, IDObra, logVI_d, 'validarInputs', 'fallida', str(response['mensaje']))
                return Response({"error": response['mensaje']}, status=400)
            
            
        
            obra = unquote(obra)
            empresa = unquote(empresa)
            uso_vehiculo = unquote(uso)
            # Obtiene ids de vehiculos en la obra
            lista_obraveh = ObrasVehiculos.objects.filter(Q(id_obra=IDObra) &
                                                      Q(fecha_alta__lte=fechaInicio) &  # El vehículo ya estaba operativo en la fecha consultada
                                                      (Q(fecha_baja__isnull=True) | Q(fecha_baja__gt=fechaInicio))  # Aún no se dio de baja o la baja es posterior
                                                      ).values_list('id_vehiculo', flat=True).distinct()
            
            
            # Obtiene patentes de vehiculos en la obra
            lista_veh = list(Vehiculo.objects.filter(Q(id_vehiculo__in=lista_obraveh)).values_list('patente', flat = True).distinct())
            # Obtiene usos de los vehiculos
            lista_uso = list(Vehiculo.objects.filter(Q(id_vehiculo__in=lista_obraveh)).annotate(upperUso=Upper('uso')).values_list('upperUso', flat = True).distinct())
            print(lista_uso)
           
            if uso_vehiculo.upper() not in lista_uso:
                logVI_f = time.time()
                logVI_d = timedelta(seconds=logVI_f - logVI_i)
                guardarLogDB(idEmpresa, IDObra, logVI_d, 'validarInputs', 'fallida', f"El parámetro uso de vehículo (strOwnerAddress) no corresponde a la obra {obra}")
                return Response({"error": f"El parámetro uso de vehículo (strOwnerAddress) no corresponde a la obra {obra}"}, status=400)
       
            logVI_f = time.time()
            logVI_d = timedelta(seconds=logVI_f - logVI_i)
            guardarLogDB(idEmpresa, IDObra, logVI_d, 'validarInputs', 'exitosa')
  
            #BUSQUEDA DE DATOS
            logBD_i = time.time()
            queryset = TableCar.objects.filter(Q(strCarNum__in=lista_veh)).exclude(strCarNum__iendswith='2G').exclude(strCarNum__startswith='ZZZ*').exclude(strCarNum__icontains='OLD').values_list('strTEID', 'strCarNum', 'strRemark')

            #metadata_car = pd.DataFrame(list(queryset), columns=['strTEID', 'strCarNum', 'strOwnerAddress', 'strInfo','strRemark'])
            metadata_car = pd.DataFrame(list(queryset), columns=['strTEID', 'strCarNum','strRemark'])
            metadata_car['IDVehiculo'] = metadata_car['strCarNum'].apply(obtener_IDVehiculo)
   
            metadata_car['IDPersonal'] = metadata_car['IDVehiculo'].apply(obtener_IDPersonal)
            print( metadata_car['IDPersonal'])
            metadata_car['strInfo'] = metadata_car['IDPersonal'].apply(obtener_NomPersonal)
            print('alo2')
            metadata_car['strOwnerAddress'] = metadata_car['strCarNum'].apply(obtener_usoVehiculo)
            


            lista_strTEID, lista_patente = metadata_car[['strTEID', 'strCarNum']].astype(str).values.T
 
            if len(queryset) == 0:
                logBD_f = time.time()
                logBD_d = timedelta(seconds=logBD_f - logBD_i)
                guardarLogDB(idEmpresa, IDObra, logBD_d, 'Búsqueda de datos', 'fallida', f"No existe información con parámetros ingresados")
                return Response({"error": "No existe información con parámetros ingresados"}, status=400)
                        
            df_data_db = pd.DataFrame()
            df_visitas = pd.DataFrame()
            df_resumen = pd.DataFrame()
            df_detencion = pd.DataFrame()
            df_exceso = pd.DataFrame()

            
            
            logBD_f = time.time()
            logBD_d = timedelta(seconds=logBD_f - logBD_i)
            guardarLogDB(idEmpresa, IDObra, logBD_d, 'Búsqueda de datos', 'exitosa')
                

            #PROCESAMIENTO DE FECHAS
            currentFechas = procesarFechaN(obra, uso_vehiculo, fechaInicio, fechaFinal)
            inicio_num = currentFechas[0]
            final_num = currentFechas[1]
            print(f'inicio_num: {inicio_num}, final_num: {final_num}')
            fechaInicio_full = currentFechas[2]
            fechaFinal_full = currentFechas[3]
            
            # PROCESO EN PARALELO PARA LECTURA DE TABLAS
            logPT_i = time.time()
            with ThreadPoolExecutor(max_workers=4) as executor:  # Ajusta `max_workers` según tu máquina
                resultados = list(executor.map(procesarTablaN, lista_strTEID,repeat(inicio_num),repeat(final_num), repeat(IDObra), repeat(idEmpresa)))
               
            # Combinar resultados procesados
            for resultado in resultados:
                df_track, track_table = resultado 
                if not df_track.empty:
                    
                    df_data_db = pd.concat([df_data_db, df_track], ignore_index=True)
              
                else:
                    logBD_d = timedelta(seconds=1)
                    guardarLogDB(idEmpresa, IDObra, logBD_d, 'procesarTablaN', 'exito', f'tabla: {track_table} sin data') 
                    
           

            
            if df_data_db.empty:                 
                logEN_i = time.time()
                mail_error_resp = enviarErrorMailN(empresa, obra, fechaInicio, uso_vehiculo, f"No existe información")               
                logEN_f = time.time()
                logEN_d = timedelta(seconds=logEN_f - logEN_i)
                guardarLogDB(idEmpresa, IDObra, logPT_d, 'enviarEmailNotificacion', 'exitosa') 
                return Response({"status":"error", "mensaje": "Sin datos en el reporte"}, status=400)
            
            logPT_f = time.time()
            logPT_d = timedelta(seconds=logPT_f - logPT_i)
            guardarLogDB(idEmpresa, IDObra, logPT_d, 'procesarTablaN', 'exitosa') 

            
            logPDT_i = time.time()

            df_full_data = pd.merge(metadata_car, df_data_db, on='strTEID')            
            df_full_data = df_full_data.drop_duplicates()
            print(f"FULL DATA CANT: {len(df_full_data)}")

            #Se procesan los datos para que las fechas tengan formato, se filtren errores y dupliquen datos
            df_full, df_trabajo = procesarDatosTrabajo(df_full_data,vcorte)
            print(f"df_full: {str(len(df_full))}")
            print(f"df_trabajo: {len(df_trabajo)}")
            nombre_shape = f"Paradas_{shape_lista[uso_vehiculo]}.shp"
            titulo_col_paradas = f'Paradas {obra_params[obra.upper()][uso_vehiculo.upper()]['tipo_parada']}'

            logPDT_f = time.time()
            logPDT_d = timedelta(seconds=logPDT_f - logPDT_i)
            guardarLogDB(idEmpresa, IDObra, logPDT_d, 'procesarDatosTrabajo', 'exitosa') 

            #PROCESAR DATOS GIS
            logPDG_i = time.time()
            #GEnerar Geometrias
            gdf_trabajo = generarGeometryN(df_trabajo,epsg) 
            gdf_full = generarGeometryN(df_full,epsg) 
            #TRabajos de interseccion espacial GIS            
            gdf_trabajo_clip = obtenerDatosInterseccionN(gdf_trabajo,nombre_shape, epsg)
            
            logPDG_f = time.time()
            logPDG_d = timedelta(seconds=logPDG_f - logPDG_i)
            guardarLogDB(idEmpresa, IDObra, logPDG_d, 'procesarDatosGis', 'exitosa')

            #REPORTE VISITAS
            logRepV_i = time.time()
            df_visitas = obtenerRepVisitas(gdf_trabajo_clip, lista_patente)
            logRepV_f = time.time()
            logRepV_d = timedelta(seconds=logRepV_f - logRepV_i)
            guardarLogDB(idEmpresa, IDObra, logRepV_d, 'obtenerRepVisitas', 'exitosa')

            #REPORTE DETENCION
            logRepD_i = time.time()
            df_detencion = obtenerRepDetencion(gdf_trabajo,minDetencion,epsg)
            logRepD_f = time.time()
            logRepD_d = timedelta(seconds=logRepD_f - logRepD_i)
            guardarLogDB(idEmpresa, IDObra, logRepD_d, 'obtenerRepDetencion', 'exitosa')        
                      
            #REPORTE EXCESO VELOCIDAD
            logRepE_i = time.time()
            df_exceso = obtenerRepExceso(df_full,uso_vehiculo.upper())
            logRepE_f = time.time()
            logRepE_d = timedelta(seconds=logRepE_f - logRepE_i)
            guardarLogDB(idEmpresa, IDObra, logRepE_d, 'obtenerRepExceso', 'exitosa')              

            #REPORTE RESUMEN
            logRepR_i = time.time()
            df_resumen = obtenerRepResumen(df_visitas, lista_patente, titulo_col_paradas, obra_params[obra.upper()][uso_vehiculo.upper()]['tipo_parada'])
            logRepR_f = time.time()
            logRepR_d = timedelta(seconds=logRepR_f - logRepR_i)
            guardarLogDB(idEmpresa, IDObra, logRepR_d, 'obtenerRepResumen', 'exitosa')  
            

            #OBTENER MAPA DE RUTA
            #path_map = generarMapasEnParalelo(lista_patente, empresa, obra, uso_vehiculo, fechaInicio, gdf_full)
            
            logRepM_i = time.time()
            for patente in lista_patente:
                gdf_full_patente = gdf_full[gdf_full['Patente'] == patente]
                resp_map = generarMapaRutasN(gdf_full_patente, patente, empresa, obra, uso_vehiculo, fechaInicio)
                if resp_map['response'] == True:
                    path_map.append(resp_map['path'])                                          
                else:
                    path_map = []  
            if len(path_map) > 0:
                logRepM_f = time.time()
                logRepM_d = timedelta(seconds=logRepM_f - logRepM_i)
                guardarLogDB(idEmpresa, IDObra, logRepM_d, 'generarMapaRutasN', 'exitosa') 
            else:
                logRepM_f = time.time()
                logRepM_d = timedelta(seconds=logRepM_f - logRepM_i)
                guardarLogDB(idEmpresa, IDObra, logRepM_d, 'generarMapaRutasN', 'fallida', f"Error - Mapas no generados")                  
            
            #Limpieza columna Chofer de df_visitas
            df_visitas = df_visitas[['ID', 'Patente', 'Entrada', 'Salida', 'Duración', 'Nombre', 'Distancia Recorrida (kilometros)']]
            
            #GENERACION DE ENVIO Y GUARDADO
            #Generacion básica de excel - datos trabajo
            try:
                
                #Palabra formal-pestaña Visitas
                special_word = f"{shape_lista[uso_vehiculo]}"
                nombre_excel = f"{shape_lista[uso_vehiculo]}_{fechaInicio}_{obra}"
                
                #GENERACION EXCEL
                logExcel_i = time.time()
                response_excel = generarExcel(fechaInicio, nombre_excel, special_word, df_resumen, df_visitas, df_detencion, df_exceso)
                contenido_excel = response_excel.content
                logExcel_f = time.time()
                logExcel_d = timedelta(seconds=logExcel_f - logExcel_i)
                guardarLogDB(idEmpresa, IDObra, logExcel_d, 'generarExcel', 'exitosa')
                
                #INGRESO A LA BD
                logBD_i = time.time()
                db_resp = guardarFullDB(fechaInicio_full, fechaFinal_full, empresa, obra,df_visitas,df_resumen,df_detencion,df_exceso, titulo_col_paradas,metadata_car)
                print(f"{db_resp['status']}")
                if db_resp['status'] == 'success':
                    logBD_f = time.time()
                    logBD_d = timedelta(seconds=logBD_f - logBD_i)
                    guardarLogDB(idEmpresa, IDObra, logBD_d, 'guardarBD', 'exitosa')
                    print('Se ingreso la informacion correctamente')                    
                    #return JsonResponse({'mensaje': db_resp['mensaje']}, status=200)
                else:
                    logBD_f = time.time()
                    logBD_d = timedelta(seconds=logBD_f - logBD_i)
                    #guardarLogDB(idEmpresa, IDObra, logBD_d, 'guardarBD', 'fallida', str(db_resp['mensaje']))
                #return JsonResponse({"error": db_resp['mensaje']}, status=400)

                #GENERACION DE CORREO 
                logEmail_i = time.time()             
                mail_resp = enviarMailN(contenido_excel, path_map, empresa, obra, fechaInicio, nombre_excel, uso_vehiculo,special_word)
                if mail_resp['status'] == 'success':
                    #eliminar los archivos de media
                    eliminarMapas(path_map)
                    logEmail_f = time.time()
                    logEmail_d = timedelta(seconds=logEmail_f - logEmail_i)
                    guardarLogDB(idEmpresa, IDObra, logEmail_d, 'enviarMailN', 'fallida', str(mail_resp['mensaje']))                    
                    #return JsonResponse({'status': 'success', 'mensaje': mail_resp['mensaje']}, status=200)
                else:
                    logEmail_f = time.time()
                    logEmail_d = timedelta(seconds=logEmail_f - logEmail_i)
                    guardarLogDB(idEmpresa, IDObra, logEmail_d, 'enviarMailN', 'exitosa')                    
                    #return JsonResponse({'status': 'error', "mensaje": mail_resp['mensaje']}, status=400)    
                
                logGlobalFinal = time.time()
                logDuracion = timedelta(seconds=logGlobalFinal - logGlobalInicio)
                guardarLogDB(idEmpresa, IDObra, logDuracion, str(f"obtenerReportesN"), 'exitosa')
       
                return JsonResponse({'status': 'success', 'mensaje': 'success'}, status=200)
                 
            
            except Exception as e:
                logGlobalFinal = time.time()
                logDuracion = timedelta(seconds=logGlobalFinal - logGlobalInicio)
                guardarLogDB(idEmpresa, IDObra, logDuracion, str(f"obtenerReportesN"), 'fallida', str(e))
                return Response({'error': str(e)}, status=400)
       

        except Exception as e:
            logGlobalFinal = time.time()
            logDuracion = timedelta(seconds=logGlobalFinal - logGlobalInicio)
            guardarLogDB(idEmpresa, IDObra, logDuracion,  str(f"obtenerReportesN"), 'fallida', str(e))
            # Manejo de excepciones
            return Response({"error": str(e)}, status=500)
       
        




def showForm(request):
    obras_lista = list(Obra.objects.filter(nombre_obra='Viña Modalidad 1').values('id_obra', 'nombre_obra', 'empresa'))
    
    lista_uso = TableCar.objects.filter(Q(strGroupName=obras_lista[0]['nombre_obra']),Q(strOwnerName='Alto Jardin')).values_list('strOwnerAddress', flat=True).distinct()
     
    return render(request, 'form.html', {'obras_lista':obras_lista, 'lista_uso': lista_uso }) 


def callReports(d, fechaInicio, fechaFinal):
    print('callReports')
    print(d)
    print(f"{fechaInicio} y {fechaFinal}")
    # Construir la URL con los parámetros adecuados
    url = f'http://127.0.0.1:8000/obtener_reportes/?obra={d["strGroupName"]}&empresa={d["strOwnerName"]}&uso={d["strOwnerAddress"]}&f_start={fechaInicio}&f_end={fechaFinal}'
    
    try:
        response = requests.get(url)  
        if response.status_code == 200:
            return response.json()  # Retornar la respuesta JSON si la solicitud es exitosa
    except requests.RequestException as e:
        print(f"Error al realizar la solicitud a {url}: {e}")
    
    return None  # Retornar None si la solicitud falla


async def fetch_report(session, url):
    async with session.get(url) as response:
        if response.status == 200:
            return await response.json()
        return None

async def callReports_async(d, fechaInicio, fechaFinal):
    print('callReports')
    print(d)
    print(f"{fechaInicio} y {fechaFinal}")
    url = f'http://127.0.0.1:8000/obtener_reportes/?obra={d["strGroupName"]}&empresa={d["strOwnerName"]}&uso={d["strOwnerAddress"]}&f_start={fechaInicio}&f_end={fechaFinal}'
    
    async with aiohttp.ClientSession() as session:
        return await fetch_report(session, url)


@api_view(['GET'])
def fullReports(request): 
    fechaInicio = request.GET.get('fecha', None) #fecha formato yyyy-mm-dd
    fechaFinal = fechaInicio
    lista_obras = list(Obra.objects.values_list('nombre_obra', flat=True))
    queryset = (
        TableCar.objects
        .filter(
            ~Q(strCarNum__startswith='ZZZ') &
            ~Q(strCarNum__endswith='2G') &
            ~Q(strCarNum__icontains='old') &
            ~Q(strCarNum__icontains='OLD') &
            ~Q(strGroupName=None),  # strGroupName IS NOT NULL
            strGroupName__in=lista_obras        
        )
        .distinct()
        .order_by('strOwnerName','strGroupName','strOwnerAddress')  # Ordenar por strGroupName
        .values('strOwnerAddress', 'strOwnerName', 'strGroupName')  # Selección de columnas
    )
    
    # Convertir a lista para la respuesta JSON
    datos = list(queryset)
    # Para debugging en caso de que algunos vehículos no salgan
    #return JsonResponse({'datos': datos})
    
    responses = []
    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = []
        for d in datos:
            # Enviar las tareas al pool de hilos
            futures.append(executor.submit(callReports, d, fechaInicio, fechaFinal))

        # Esperar a que todas las tareas terminen y recoger los resultados
        for future in futures:
            result = future.result()
            if result:
                responses.append(result)

    return Response(responses)  # Retornar todas las respuestas


class FullReportsView(APIView):
    async def get(self, request, *args, **kwargs): 
        fechaInicio = request.GET.get('f_start', None)  # Fecha formato yyyy-mm-dd
        fechaFinal = request.GET.get('f_end', None)

        # Obtener las obras
        lista_obras = list(Obra.objects.values_list('nombre_obra', flat=True))
        
        queryset = (
            TableCar.objects
            .filter(
                ~Q(strCarNum__startswith='ZZZ') &
                ~Q(strCarNum__endswith='2G') &
                ~Q(strCarNum__icontains='old') &
                ~Q(strCarNum__icontains='OLD') &
                ~Q(strGroupName=None),  # strGroupName IS NOT NULL
                strGroupName__in=lista_obras        
            )
            .distinct()
            .order_by('strGroupName')  # Ordenar por strGroupName
            .values('strOwnerAddress', 'strOwnerName', 'strGroupName')  # Selección de columnas
        )

        # Convertir el queryset a una lista de diccionarios
        datos = list(queryset)
        
        # Función asíncrona para hacer la solicitud HTTP
        async def callReports2(d, fechaInicio, fechaFinal):
            url = f'http://127.0.0.1:8000/obtener_reportes/?obra={d["strGroupName"]}&empresa={d["strOwnerName"]}&uso={d["strOwnerAddress"]}&f_start={fechaInicio}&f_end={fechaFinal}'
            async with aiohttp.ClientSession() as session:
                async with session.get(url) as response:
                    if response.status == 200:
                        return await response.json()  # Retorna el JSON si la respuesta es exitosa
                    return None  # Retorna None si hay un error en la respuesta
        
        # Ejecutar todas las tareas de solicitud en paralelo usando asyncio
        tasks = [callReports2(d, fechaInicio, fechaFinal) for d in datos]
        responses = await asyncio.gather(*tasks)  # Ejecutar todas las tareas de manera asíncrona

        # Filtrar las respuestas no None
        filtered_responses = [response for response in responses if response is not None]

        return Response({'datos': filtered_responses})


