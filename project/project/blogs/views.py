from django.shortcuts import render,redirect
from django.http import HttpResponse
from influxdb import InfluxDBClient
import datetime
import os

def hello(request):
    #Query Data From Model
    #return HttpResponse('Heart')
    return render(request,'index.php',{'products':'heart'})


def searchDB(request):
    client = InfluxDBClient(host=os.environ.get('INFLUX_HOST', 'localhost'),
                            port=int(os.environ.get('INFLUX_PORT', '8086')))
    client.switch_database(os.environ.get('INFLUX_DB', 'home_power'))

    # startdate = request.GET['startdate']
    # starttime = request.GET['starttime']
    # enddate = request.GET['enddate']
    # endtime = request.GET['endtime']
    startdate = str(request.GET['startdate'])
    starttime = str(request.GET['starttime'])+':00'
    enddate = str(request.GET['enddate'])
    endtime = str(request.GET['endtime'])+':00'
    # Readings written by bridge/mqtt_to_influx.py: measurement "power", field "value" (watts)
    querydb = 'SELECT "value" FROM "power" WHERE time >= $start AND time < $end'
    results = client.query(querydb, bind_params={
        'start': '{} {}'.format(startdate, starttime),
        'end': '{} {}'.format(enddate, endtime),
    })
    points = results.get_points()
    data=0
    n=0

    # #test1
    # for i in points:
    #     data+= float(i['value'])
    #     n+=1
    # data= (data/n)
    # print(data)
    # print("{:.2f}".format(data))
    # print(startdate)
    # year, month, day  = list(map(int,startdate.split('-')))
    # hour, minute, second  = list(map(int,starttime.split(':')))
   
    # a = datetime.datetime(year, month, day, hour, minute, second)
    # year, month, day  = list(map(int,enddate.split('-')))
    # hour, minute, second  = list(map(int,endtime.split(':')))
   
    # b = datetime.datetime(year, month, day, hour, minute, second)
    # c = b-a

    # print('Difference: ', c)
    # minutes = c.total_seconds() / 60
    # print('Total difference in minutes: ', minutes)
    

   
    # price = "{:.2f}".format(data*(minutes/60)/1000)
    # print(price)

    #test2
    for i in points:
        data+= (float(i['value'])/(1000*60))
        n+=1

    price = "{:.6f}".format(data)


    return render(request,'index.php',{'startdate':startdate,'starttime':starttime,'enddate':enddate,'endtime':endtime,'price':price})