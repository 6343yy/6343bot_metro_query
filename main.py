from astrbot.api.event import filter, AstrMessageEvent, MessageEventResult
from astrbot.api.star import Context, Star, register
from astrbot.api import logger
import json
import asyncio
import openpyxl as xl

@register("6343bot_metro_query", "metro_query", "查询地铁票价、乘车路线", "0.2.0")
class MetroQuery(Star):
    def __init__(self, context: Context):
        super().__init__(context)

    async def initialize(self):
        """可选择实现异步的插件初始化方法，当实例化该插件类之后会自动调用该方法。"""
        with open("../metro query/metro-query json/Guangzhou Metro Stations.json", "r", encoding="utf-8") as f:
            self.guangzhou_station_list = json.load(f)
        with open("../metro query/metro-query json/Shenzhen Metro Stations.json", "r", encoding="utf-8") as f:
            self.shenzhen_station_list = json.load(f)

        
        self.dongguan_fare_sheet = xl.load_workbook("../metro query/metro-query xlsx/DongguanMetroFare.xlsx").active
        self.guangzhou_fare_sheet = xl.load_workbook("../metro query/metro-query xlsx/GuangzhouMetroFare.xlsx").active
        self.shenzhen_fare_sheet_ordi = xl.load_workbook("../metro query/metro-query xlsx/ShenzhenMetroFareOrdinary.xlsx").active
        self.shenzhen_fare_sheet_busi = xl.load_workbook("../metro query/metro-query xlsx/ShenzhenMetroFareBusiness.xlsx").active


    # 注册指令的装饰器。指令名为 helloworld。注册成功后，发送 `/helloworld` 就会触发这个指令，并回复 `你好, {user_name}!`
    @filter.command("metro", alias={'查地铁', '坐地铁', '地铁路线'})
    async def metro(self, event: AstrMessageEvent, start_stop: str, end_stop: str = "", city: str = ""):
        """查询地铁乘车路径""" # 这是 handler 的描述，将会被解析方便用户了解插件内容。建议填写。
        user_name = event.get_sender_name()
        message_str = event.message_str # 用户发的纯文本消息字符串
        message_chain = event.get_messages() # 用户所发的消息的消息链 # from astrbot.api.message_components import *
        logger.info(message_chain)
        found = 0
        tip_str = '正在查询，请耐心等待10~30秒'
        '''下面是指令核心部分'''
        if end_stop == '' and city == '':
            yield event.plain_result('请同时输入出发站和目的站')
            return

        if city == '' or city == '广州' or city == 'GZ' or city == 'gz' :
            if start_stop in self.guangzhou_station_list and end_stop in self.guangzhou_station_list:
                yield event.plain_result(tip_str)

                # 先查找有没有先前记录
                with open("../metro query/metro-query json/query result guangzhou.json", "r", encoding="utf-8") as f:
                    guangzhou_metro_results = json.load(f)
                    if start_stop in guangzhou_metro_results and end_stop in guangzhou_metro_results[start_stop]:
                        yield event.plain_result(guangzhou_metro_results[start_stop][end_stop].strip())
                        found = 1

                # 运行查询程序
                try :
                    process = await asyncio.create_subprocess_exec(
                        'python', '../metro query/metro-query py/GZMetro Spider.py', 
                        start_stop, end_stop,
                        stdout=asyncio.subprocess.PIPE,
                        stderr=asyncio.subprocess.PIPE
                    )
                    stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=90)
                    output_data = json.loads(stdout.decode())
                except : # 发生错误则直接返回提示
                    yield event.plain_result('查询失败，可能是官方网站出错了，请重试一遍')
                    return

                output_str = f'从 {start_stop} 到 {end_stop} \n[广州地铁/佛山地铁/广东城际]\n'
                for i in range(len(output_data)):
                    output_str += f'{output_data[i]}\n'

                # 保存查询结果
                with open("../metro query/metro-query json/query result guangzhou.json", "r+", encoding="utf-8") as f:
                    guangzhou_metro_results = json.load(f)
                    if start_stop not in guangzhou_metro_results:
                        guangzhou_metro_results[start_stop] = {}
                    guangzhou_metro_results[start_stop][end_stop] = output_str.strip()
                    f.seek(0)
                    json.dump(guangzhou_metro_results, f, indent=4, ensure_ascii=False)
                    f.truncate()

                # 发送消息
                if found == 0:
                    yield event.plain_result(output_str.strip())
                return

        if city == '' or city == '深圳' or city == 'SZ' or city == 'sz' :
            if start_stop in self.shenzhen_station_list and end_stop in self.shenzhen_station_list:
                yield event.plain_result(tip_str)

                # 先查找有没有先前记录
                with open("../metro query/metro-query json/query result shenzhen.json", "r", encoding="utf-8") as f:
                    shenzhen_metro_results = json.load(f)
                    if start_stop in shenzhen_metro_results and end_stop in shenzhen_metro_results[start_stop]:
                        yield event.plain_result(shenzhen_metro_results[start_stop][end_stop].strip())
                        found = 1

                # 运行查询程序
                try :
                    process = await asyncio.create_subprocess_exec(
                        'python', '../metro query/metro-query py/SZMC Spider.py', 
                        start_stop, end_stop,
                        stdout=asyncio.subprocess.PIPE,
                        stderr=asyncio.subprocess.PIPE
                    )
                    stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=60)
                    output_data = json.loads(stdout.decode())
                except : # 发生错误则直接返回提示
                    yield event.plain_result('查询失败，可能是官方网站出错了，请重试一遍')
                    return

                output_str = f'从 {start_stop} 到 {end_stop} [深圳地铁]\n'
                for i in range(len(output_data)):
                    output_str += f'{output_data[i]}\n'

                # 保存查询结果
                with open("../metro query/metro-query json/query result shenzhen.json", "r+", encoding="utf-8") as f:
                    shenzhen_metro_results = json.load(f)
                    if start_stop not in shenzhen_metro_results:
                        shenzhen_metro_results[start_stop] = {}
                    shenzhen_metro_results[start_stop][end_stop] = output_str.strip()
                    f.seek(0)
                    json.dump(shenzhen_metro_results, f, indent=4, ensure_ascii=False)
                    f.truncate()

                # 发送消息
                if found == 0:
                    yield event.plain_result(output_str.strip())
                return
            
        yield event.plain_result('好像没查到你说的车站呢……\n目前仅支持查询广州、佛山、深圳地铁')


    @filter.command("fare", alias={'查票价', '地铁票价'})
    async def fare(self, event: AstrMessageEvent, start_stop: str, end_stop: str = ""):
        """查询地铁票价""" # 这是 handler 的描述，将会被解析方便用户了解插件内容。建议填写。
        user_name = event.get_sender_name()
        message_str = event.message_str # 用户发的纯文本消息字符串
        message_chain = event.get_messages() # 用户所发的消息的消息链 # from astrbot.api.message_components import *
        logger.info(message_chain)
        found = 0
        '''下面是指令核心部分'''

        # 没给出终点时，计算票价折扣
        if end_stop == "" :
            try :
                fare = float(start_stop)
                if 0 < fare <= 3 :
                    yield event.plain_result(
                        f'原价: {fare}元\n' +
                        f'深圳通（常规公交）: {fare*0.8:.2f}\n' +
                        f'深圳通（地铁普通票）: {fare*0.95:.2f}\n' +
                        f'羊城通（刷满80）: {fare*0.8:.2f}\n' +
                        f'羊城通（刷满200）: {fare*0.5:.2f}' 
                    )
                elif 3 < fare <= 6 :
                    yield event.plain_result(
                        f'原价: {fare}元\n' +
                        f'深圳通（常规公交）: {3*0.8+(fare-3)*0.75:.2f}\n' +
                        f'深圳通（地铁普通票）: {fare*0.95:.2f}\n' +
                        f'羊城通（刷满80）: {fare*0.8:.2f}\n' +
                        f'羊城通（刷满200）: {fare*0.5:.2f}' 
                    )
                elif fare > 6 :
                    yield event.plain_result(
                        f'原价: {fare}元\n' +
                        f'深圳通（常规公交）: {3*0.8+3*0.75+(fare-6)*0.65:.2f}\n' +
                        f'深圳通（地铁普通票）: {fare*0.95:.2f}\n' +
                        f'羊城通（刷满80）: {fare*0.8:.2f}\n' +
                        f'羊城通（刷满200）: {fare*0.5:.2f}' 
                    )
                return
            except :
                pass

        # 给出终点
        output_str = f'从 {start_stop} 到 {end_stop}\n'

        dg_found = 0
        for dg_row in range(3, self.dongguan_fare_sheet.max_row+1):
            if self.dongguan_fare_sheet.cell(row=dg_row, column=2).value == start_stop:
                dg_found += 1
                break
        for dg_col in range(3, self.dongguan_fare_sheet.max_column+1):
            if self.dongguan_fare_sheet.cell(row=2, column=dg_col).value == end_stop:
                dg_found += 1
                break
        if dg_found == 2:
            dg_fare = self.dongguan_fare_sheet.cell(row=dg_row, column=dg_col).value
            output_str += f'东莞地铁票价: {dg_fare}\n'

        gz_found = 0
        for gz_row in range(3, self.guangzhou_fare_sheet.max_row+1):
            if self.guangzhou_fare_sheet.cell(row=gz_row, column=2).value == start_stop:
                gz_found += 1
                break
        for gz_col in range(3, self.guangzhou_fare_sheet.max_column+1):
            if self.guangzhou_fare_sheet.cell(row=7, column=gz_col).value == end_stop:
                gz_found += 1
                break
        if gz_found == 2:
            gz_fare = self.guangzhou_fare_sheet.cell(row=gz_row, column=gz_col).value
            output_str += f'广州/佛山地铁票价: {gz_fare}\n'

        sz_found = 0
        for sz_row in range(3, self.shenzhen_fare_sheet_ordi.max_row+1):
            if self.shenzhen_fare_sheet_ordi.cell(row=sz_row, column=3).value == start_stop:
                sz_found += 1
                break
        for sz_col in range(3, self.shenzhen_fare_sheet_ordi.max_column+1):
            if self.shenzhen_fare_sheet_ordi.cell(row=3, column=sz_col).value == end_stop:
                sz_found += 1
                break
        if sz_found == 2:
            sz_fare_ordi = self.shenzhen_fare_sheet_ordi.cell(row=sz_row, column=sz_col).value
            sz_fare_busi = self.shenzhen_fare_sheet_busi.cell(row=sz_row, column=sz_col).value
            output_str += f'深圳地铁普通票价: {sz_fare_ordi}\n'
            output_str += f'深圳地铁商务票价: {sz_fare_busi}\n'

        if output_str == f'从 {start_stop} 到 {end_stop}\n':
            yield event.plain_result('好像没查到你说的车站呢……\n快速查询支持广州、佛山、东莞、深圳地铁票价')
        else:
            yield event.plain_result(output_str.strip())

    async def terminate(self):
        """可选择实现异步的插件销毁方法，当插件被卸载/停用时会调用。"""
