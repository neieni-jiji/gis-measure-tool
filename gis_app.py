import streamlit as st
import folium
from streamlit_folium import st_folium
from geopy.distance import geodesic
import json
from typing import List, Dict, Tuple
import pandas as pd
import math
import base64
from PIL import Image
import os

class EnhancedGISApp:
    def __init__(self):
        self.map_center = [35.0, 105.0]  # 中国中心
        self.zoom_start = 4
        self.measurements = []
        self.notes = []
        self.map_types = {
            "行政区划图": "OpenStreetMap",
            "卫星地图": "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
            "交通图": "https://{s}.tile.openstreetmap.fr/hot/{z}/{x}/{y}.png",
            "地形图": "https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png",
            "深色地图": "CartoDB dark_matter"
        }
    
    def set_background_image(self, image_path):
        """设置背景图片"""
        if os.path.exists(image_path):
            with open(image_path, "rb") as image_file:
                encoded_string = base64.b64encode(image_file.read()).decode()
            st.markdown(
                f"""
                <style>
                .stApp {{
                    background-image: url("data:image/jpg;base64,{encoded_string}");
                    background-size: cover;
                    background-position: center;
                }}
                </style>
                """,
                unsafe_allow_html=True
            )
    
    def create_welcome_page(self):
        """创建欢迎页面 - 使用纯Streamlit组件"""
        col1, col2, col3 = st.columns([1, 8, 1])
        with col2:
            # 标题
            st.markdown("<h1 style='text-align: center; color: #1f77b4;'>🗺️ 欢迎使用地图测量工具</h1>", 
                       unsafe_allow_html=True)
            st.markdown("<h3 style='text-align: center; color: #666; margin-bottom: 50px;'>专业的地理信息系统工具，助您轻松测量与分析</h3>", 
                       unsafe_allow_html=True)
            
            # 功能卡片
            col_f1, col_f2, col_f3, col_f4 = st.columns(4)
            with col_f1:
                with st.container(border=True):
                    st.markdown("### 📏 精准测量")
                    st.write("支持距离和面积的精确计算，多种单位选择")
            with col_f2:
                with st.container(border=True):
                    st.markdown("### 🗺️ 多源地图")
                    st.write("提供行政、卫星、交通等多种地图类型")
            with col_f3:
                with st.container(border=True):
                    st.markdown("### 📝 智能标注")
                    st.write("轻松添加位置备注和标记信息")
            with col_f4:
                with st.container(border=True):
                    st.markdown("### 💾 数据导出")
                    st.write("测量结果一键导出，方便数据分析")
            
            st.markdown("---")
            
            # 开始按钮
            st.markdown("<p style='text-align: center; color: #666; margin-top: 30px;'>点击下方按钮开始使用</p>", 
                       unsafe_allow_html=True)
            
            if st.button("🚀 进入体验", key="enter_app", use_container_width=True):
                st.session_state.page = "main"
                st.rerun()
    
    def create_map(self, map_type: str = "行政区划图") -> folium.Map:
        """创建基础地图"""
        tile_layer = self.map_types.get(map_type, "OpenStreetMap")
        
        m = folium.Map(
            location=self.map_center,
            zoom_start=self.zoom_start,
            tiles=None  # 不自动添加默认瓦片
        )
        
        if map_type == "卫星地图" or map_type == "交通图" or map_type == "地形图":
            folium.TileLayer(
                tiles=tile_layer,
                attr="Map data &copy; OpenStreetMap contributors",
                name=map_type
            ).add_to(m)
        else:
            folium.TileLayer(
                tile_layer,
                attr="Map data &copy; OpenStreetMap contributors",
                name=map_type
            ).add_to(m)
        
        # 添加图层控制
        for name, tiles in self.map_types.items():
            if name != map_type:
                if name in ["卫星地图", "交通图", "地形图"]:
                    folium.TileLayer(
                        tiles=tiles,
                        attr="Map data &copy; OpenStreetMap contributors",
                        name=name
                    ).add_to(m)
                else:
                    folium.TileLayer(
                        tiles,
                        attr="Map data &copy; OpenStreetMap contributors",
                        name=name
                    ).add_to(m)
        
        folium.LayerControl().add_to(m)
        return m
    
    def calculate_distance(self, point1: List[float], point2: List[float]) -> float:
        """计算两点间距离（公里）"""
        return geodesic(point1, point2).kilometers
    
    def calculate_area(self, points: List[List[float]]) -> float:
        """计算多边形面积（平方公里）- 使用更精确的球面计算"""
        if len(points) < 3:
            return 0.0
        
        # 使用更精确的球面多边形面积计算
        total_area = 0.0
        n = len(points)
        
        for i in range(n):
            j = (i + 1) % n
            lat1, lon1 = points[i]
            lat2, lon2 = points[j]
            
            total_area += math.radians(lon2 - lon1) * (
                2 + math.sin(math.radians(lat1)) + math.sin(math.radians(lat2))
            )
        
        # 地球半径（公里）
        earth_radius = 6371.0
        area = abs(total_area) * earth_radius ** 2 / 2.0
        return area
    
    def add_distance_measurement(self, map_obj: folium.Map, points: List[List[float]], unit: str = 'km'):
        """添加距离测量"""
        if len(points) == 2:
            distance_km = self.calculate_distance(points[0], points[1])
            
            # 单位转换
            if unit == 'm':
                distance = distance_km * 1000
                unit_display = 'm'
            elif unit == 'mile':
                distance = distance_km * 0.621371
                unit_display = 'mile'
            else:
                distance = distance_km
                unit_display = 'km'
            
            # 添加线段
            folium.PolyLine(
                points,
                popup=f"距离: {distance:.2f} {unit_display}",
                color='red',
                weight=4,
                opacity=0.8
            ).add_to(map_obj)
            
            # 添加端点标记
            for i, point in enumerate(points):
                folium.CircleMarker(
                    point,
                    radius=6,
                    popup=f"点 {i+1}",
                    color='red',
                    fill=True,
                    fillColor='red'
                ).add_to(map_obj)
            
            # 添加中点标记显示距离
            mid_point = [
                (points[0][0] + points[1][0]) / 2,
                (points[0][1] + points[1][1]) / 2
            ]
            
            folium.Marker(
                mid_point,
                popup=f"距离: {distance:.2f} {unit_display}",
                icon=folium.DivIcon(html=f"""
                    <div style='
                        background: white; 
                        border: 2px solid red; 
                        border-radius: 15px; 
                        padding: 8px 12px;
                        font-weight: bold;
                        font-size: 14px;
                        box-shadow: 2px 2px 5px rgba(0,0,0,0.3);
                    '>📏 {distance:.2f} {unit_display}</div>
                """)
            ).add_to(map_obj)
            
            self.measurements.append({
                'type': 'distance',
                'points': points,
                'value': distance,
                'unit': unit_display
            })
    
    def add_area_measurement(self, map_obj: folium.Map, points: List[List[float]], unit: str = 'km²'):
        """添加面积测量"""
        if len(points) >= 3:
            area_km2 = self.calculate_area(points)
            
            # 单位转换
            if unit == 'm²':
                area = area_km2 * 1000000
                unit_display = 'm²'
            elif unit == 'hectare':
                area = area_km2 * 100
                unit_display = 'hectare'
            elif unit == 'acre':
                area = area_km2 * 247.105
                unit_display = 'acre'
            else:
                area = area_km2
                unit_display = 'km²'
            
            # 添加多边形
            folium.Polygon(
                points,
                popup=f"面积: {area:.2f} {unit_display}",
                color='blue',
                fill_color='blue',
                fill_opacity=0.3,
                weight=3
            ).add_to(map_obj)
            
            # 添加顶点标记
            for i, point in enumerate(points):
                folium.CircleMarker(
                    point,
                    radius=5,
                    popup=f"顶点 {i+1}",
                    color='blue',
                    fill=True
                ).add_to(map_obj)
            
            # 计算中心点添加面积标注
            center_lat = sum(p[0] for p in points) / len(points)
            center_lon = sum(p[1] for p in points) / len(points)
            
            folium.Marker(
                [center_lat, center_lon],
                popup=f"面积: {area:.2f} {unit_display}",
                icon=folium.DivIcon(html=f"""
                    <div style='
                        background: white; 
                        border: 2px solid blue; 
                        border-radius: 15px; 
                        padding: 8px 12px;
                        font-weight: bold;
                        font-size: 14px;
                        box-shadow: 2px 2px 5px rgba(0,0,0,0.3);
                    '>🔷 {area:.2f} {unit_display}</div>
                """)
            ).add_to(map_obj)
            
            self.measurements.append({
                'type': 'area',
                'points': points,
                'value': area,
                'unit': unit_display
            })
    
    def add_note_marker(self, map_obj: folium.Map, position: List[float], note: str):
        """添加备注标记"""
        folium.Marker(
            position,
            popup=folium.Popup(f"<b>备注:</b><br>{note}", max_width=300),
            tooltip="点击查看备注",
            icon=folium.Icon(color='green', icon='info-sign', prefix='fa')
        ).add_to(map_obj)
        
        self.notes.append({
            'position': position,
            'note': note,
            'timestamp': pd.Timestamp.now()
        })
    
    def export_measurements(self):
        """导出测量数据"""
        if not self.measurements:
            return None
        
        data = []
        for i, measurement in enumerate(self.measurements):
            if measurement['type'] == 'distance':
                row = {
                    '序号': i+1,
                    '类型': '距离测量',
                    '值': f"{measurement['value']:.2f}",
                    '单位': measurement['unit'],
                    '点数': 2
                }
            else:
                row = {
                    '序号': i+1,
                    '类型': '面积测量',
                    '值': f"{measurement['value']:.2f}",
                    '单位': measurement['unit'],
                    '点数': len(measurement['points'])
                }
            data.append(row)
        
        return pd.DataFrame(data)
    
    def clear_all_data(self):
        """清除所有数据"""
        self.measurements = []
        self.notes = []
        st.session_state.click_points = []

def main():
    # 设置页面配置
    st.set_page_config(
        page_title="高级GIS地图工具",
        page_icon="🗺️",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # 初始化会话状态
    if 'page' not in st.session_state:
        st.session_state.page = "welcome"
    if 'app' not in st.session_state:
        st.session_state.app = EnhancedGISApp()
    if 'click_points' not in st.session_state:
        st.session_state.click_points = []
    if 'measurement_mode' not in st.session_state:
        st.session_state.measurement_mode = "无"
    if 'note_text' not in st.session_state:
        st.session_state.note_text = ""
    if 'map_type' not in st.session_state:
        st.session_state.map_type = "行政区划图"
    
    app = st.session_state.app
    
    # 欢迎页面
    if st.session_state.page == "welcome":
        # 设置欢迎页面背景图片
        welcome_bg_path = r"D:\GIS MAP\photo\首页.jpg"
        app.set_background_image(welcome_bg_path)
        app.create_welcome_page()
        return
    
    # 主应用页面
    st.title("🗺️ 高级GIS地图测量工具")
    st.markdown("专业的地理信息系统工具 - 测量距离、面积，添加位置备注，支持多种地图类型")
    
    # 侧边栏控制
    with st.sidebar:
        st.header("🎛️ 地图控制")
        
        # 地图类型选择
        st.subheader("🗺️ 地图类型")
        map_type = st.selectbox(
            "选择地图类型:",
            list(app.map_types.keys()),
            key="map_type"
        )
        
        # 单位设置
        st.subheader("📐 单位设置")
        col1, col2 = st.columns(2)
        with col1:
            distance_unit = st.selectbox("距离单位:", ['km', 'm', 'mile'], key="distance_unit")
        with col2:
            area_unit = st.selectbox("面积单位:", ['km²', 'm²', 'hectare', 'acre'], key="area_unit")
        
        # 测量工具
        st.subheader("🛠️ 测量工具")
        measurement_mode = st.radio(
            "选择测量模式:",
            ["无", "距离测量", "面积测量", "添加备注", "路径测量"],
            key="measurement_mode"
        )
        
        if measurement_mode == "距离测量":
            st.info("📍 在地图上点击两个点测量距离")
            if st.session_state.click_points:
                st.write(f"已选择点: {len(st.session_state.click_points)}/2")
                
        elif measurement_mode == "面积测量":
            st.info("🔷 在地图上点击多个点围成多边形测量面积")
            if st.session_state.click_points:
                st.write(f"已选择点: {len(st.session_state.click_points)}")
                if len(st.session_state.click_points) >= 3:
                    st.success("✅ 点击下方按钮完成面积测量")
                    
        elif measurement_mode == "路径测量":
            st.info("🔄 点击多个点创建路径，测量总距离")
            if st.session_state.click_points:
                st.write(f"路径点: {len(st.session_state.click_points)}")
                if len(st.session_state.click_points) >= 2:
                    total_distance = 0
                    for i in range(len(st.session_state.click_points)-1):
                        total_distance += app.calculate_distance(
                            st.session_state.click_points[i],
                            st.session_state.click_points[i+1]
                        )
                    st.success(f"路径总长: {total_distance:.2f} km")
                    
        elif measurement_mode == "添加备注":
            st.text_area("📝 备注内容:", key="note_text", height=100)
            st.info("📍 在地图上点击添加备注位置")
        
        # 操作按钮
        st.subheader("⚡ 操作控制")
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🗑️ 清除当前", use_container_width=True):
                st.session_state.click_points = []
                st.rerun()
        with col2:
            if st.button("💾 导出数据", use_container_width=True):
                df = app.export_measurements()
                if df is not None:
                    st.download_button(
                        label="📥 下载CSV",
                        data=df.to_csv(index=False).encode('utf-8'),
                        file_name="测量数据.csv",
                        mime="text/csv",
                        use_container_width=True
                    )
        
        if st.button("🧹 清除所有数据", use_container_width=True):
            app.clear_all_data()
            st.rerun()
        
        # 测量结果
        if app.measurements:
            st.subheader("📊 测量结果")
            for i, measurement in enumerate(app.measurements):
                if measurement['type'] == 'distance':
                    st.success(f"📏 距离 {i+1}: {measurement['value']:.2f} {measurement['unit']}")
                else:
                    st.info(f"🔷 面积 {i+1}: {measurement['value']:.2f} {measurement['unit']}")
        
        # 位置备注
        if app.notes:
            st.subheader("📝 位置备注")
            for i, note in enumerate(app.notes):
                st.write(f"📍 备注 {i+1}: {note['note']}")
        
        # 返回欢迎页面
        if st.button("🏠 返回首页", use_container_width=True):
            st.session_state.page = "welcome"
            st.rerun()

    # 创建地图
    m = app.create_map(st.session_state.map_type)
    
    # 实时显示已选择的点
    for i, point in enumerate(st.session_state.click_points):
        color = 'red' if measurement_mode == "距离测量" else 'blue' if measurement_mode == "面积测量" else 'purple'
        folium.CircleMarker(
            point,
            radius=8,
            popup=f"点 {i+1}",
            color=color,
            fill=True,
            fillColor=color,
            fillOpacity=0.7
        ).add_to(m)
    
    # 实时显示测量轮廓
    if measurement_mode == "面积测量" and len(st.session_state.click_points) >= 2:
        folium.PolyLine(
            st.session_state.click_points + [st.session_state.click_points[0]] if len(st.session_state.click_points) >= 3 else st.session_state.click_points,
            color='blue',
            weight=3,
            dash_array='5, 5',
            opacity=0.7
        ).add_to(m)
    
    elif measurement_mode == "路径测量" and len(st.session_state.click_points) >= 2:
        folium.PolyLine(
            st.session_state.click_points,
            color='purple',
            weight=3,
            opacity=0.7
        ).add_to(m)
        
        # 显示路径分段距离
        for i in range(len(st.session_state.click_points)-1):
            segment_distance = app.calculate_distance(
                st.session_state.click_points[i],
                st.session_state.click_points[i+1]
            )
            mid_point = [
                (st.session_state.click_points[i][0] + st.session_state.click_points[i+1][0]) / 2,
                (st.session_state.click_points[i][1] + st.session_state.click_points[i+1][1]) / 2
            ]
            folium.Marker(
                mid_point,
                icon=folium.DivIcon(html=f"""
                    <div style='
                        background: white; 
                        border: 2px solid purple; 
                        border-radius: 10px; 
                        padding: 4px 8px;
                        font-weight: bold;
                        font-size: 12px;
                    '>{segment_distance:.1f}km</div>
                """)
            ).add_to(m)
    
    # 处理地图交互
    map_data = st_folium(
        m,
        key="main_map",
        width=1200,
        height=700,
        returned_objects=["last_clicked"]
    )
    
    # 处理点击事件
    if map_data.get("last_clicked"):
        clicked_point = [
            map_data["last_clicked"]["lat"],
            map_data["last_clicked"]["lng"]
        ]
        
        if measurement_mode == "距离测量":
            st.session_state.click_points.append(clicked_point)
            if len(st.session_state.click_points) == 2:
                app.add_distance_measurement(m, st.session_state.click_points, st.session_state.distance_unit)
                st.session_state.click_points = []
                st.rerun()
                
        elif measurement_mode == "面积测量":
            st.session_state.click_points.append(clicked_point)
            st.rerun()
            
        elif measurement_mode == "路径测量":
            st.session_state.click_points.append(clicked_point)
            st.rerun()
            
        elif measurement_mode == "添加备注" and st.session_state.note_text:
            app.add_note_marker(m, clicked_point, st.session_state.note_text)
            st.session_state.note_text = ""
            st.rerun()
    
    # 测量完成按钮
    if (measurement_mode == "面积测量" and 
        len(st.session_state.click_points) >= 3 and
        st.button("✅ 完成面积测量", use_container_width=True)):
        app.add_area_measurement(m, st.session_state.click_points, st.session_state.area_unit)
        st.session_state.click_points = []
        st.rerun()
    
    if (measurement_mode == "路径测量" and 
        len(st.session_state.click_points) >= 2 and
        st.button("✅ 完成路径测量", use_container_width=True)):
        # 添加路径总距离标记
        total_distance = 0
        for i in range(len(st.session_state.click_points)-1):
            total_distance += app.calculate_distance(
                st.session_state.click_points[i],
                st.session_state.click_points[i+1]
            )
        
        center_lat = sum(p[0] for p in st.session_state.click_points) / len(st.session_state.click_points)
        center_lon = sum(p[1] for p in st.session_state.click_points) / len(st.session_state.click_points)
        
        folium.Marker(
            [center_lat, center_lon],
            popup=f"路径总长: {total_distance:.2f} km",
            icon=folium.DivIcon(html=f"""
                <div style='
                    background: white; 
                    border: 2px solid purple; 
                    border-radius: 15px; 
                    padding: 8px 12px;
                    font-weight: bold;
                    font-size: 14px;
                '>🔄 {total_distance:.2f} km</div>
            """)
        ).add_to(m)
        
        app.measurements.append({
            'type': 'path',
            'points': st.session_state.click_points,
            'value': total_distance,
            'unit': 'km'
        })
        
        st.session_state.click_points = []
        st.rerun()

# 直接运行主函数
if __name__ == "__main__":
    main()