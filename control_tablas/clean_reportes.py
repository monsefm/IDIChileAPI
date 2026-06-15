from control_gambd.models  import *
from reporte_logs.models import *

def cleanRepJ():
    if ReporteJornada.objects.all().count() > 0:    
        try:
            report_object = ReporteJornada.objects.all()                  
            cant_data = report_object.delete() 
            print(f"Se han borrados {cant_data[0]} fila(s)")               
        except:  
            print(f"Ha ocurrido un problema al intentar borrar filas de ReporteJornada")
    else:
        print(f"La tabla ReporteJornada está vacía")


def cleanRepLI():
    if ReporteLugaresInteres.objects.all().count() > 0:    
        try:
            report_object = ReporteLugaresInteres.objects.all()                  
            cant_data = report_object.delete() 
            print(f"Se han borrados {cant_data[0]} fila(s)")               
        except:  
            print(f"Ha ocurrido un problema al intentar borrar filas de ReporteLugaresInteres")
    else:
        print(f"La tabla ReporteLugaresInteres está vacía")


def cleanRepP():
    if ReporteParadas.objects.all().count() > 0:    
        try:
            report_object = ReporteParadas.objects.all()                  
            cant_data = report_object.delete() 
            print(f"Se han borrados {cant_data[0]} fila(s)")               
        except:  
            print(f"Ha ocurrido un problema al intentar borrar filas de ReporteParadas")
    else:
        print(f"La tabla ReporteParadas está vacía")


def cleanRepEV():
    if ReporteExcesoVelocidad.objects.all().count() > 0:    
        try:
            report_object = ReporteExcesoVelocidad.objects.all()                  
            cant_data = report_object.delete() 
            print(f"Se han borrados {cant_data[0]} fila(s)")               
        except:  
            print(f"Ha ocurrido un problema al intentar borrar filas de ReporteExcesoVelocidad")
    else:
        print(f"La tabla ReporteExcesoVelocidad está vacía")


def cleanLogs():
    if RegistroLogs.objects.all().count() > 0:    
        try:
            report_object = RegistroLogs.objects.all()                  
            cant_data = report_object.delete() 
            print(f"Se han borrados {cant_data[0]} fila(s)")               
        except:  
            print(f"Ha ocurrido un problema al intentar borrar filas de RegistroLogs")
    else:
        print(f"La tabla RegistroLogs está vacía")


def cleanAll():
    cleanRepJ()
    cleanRepLI()
    cleanRepP()
    cleanRepEV()
    cleanLogs()