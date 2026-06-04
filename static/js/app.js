/**
 * 主应用逻辑 - Vue 3 Composition API
 * 支持多场景、点击选点、地图模式
 */
const { createApp, ref, reactive, computed, onMounted, nextTick, watch } = Vue;

const App = {
  setup() {
    // ── 场景配置 ──
    const form = reactive({
      accident_type: 'pool_fire',
      chemical: 'gasoline',
      leak_mass: 40000,
      tank_pressure: 1200000,
      ambient_pressure: 101325,
      ambient_temp: 293,
      wind_speed: 3,
      wind_direction: 0,
      atmospheric_stability: 'D',
      ground_type: 'concrete',
      leak_diameter: 0.25,
      duration: 1800,
      yield_kt: 15,
      burst_height: 600,
      burst_type: 'airburst',
      thermal_visibility: 0.9,
      weather_condition: 'sunny',
      humidity: 60,
      cloud_cover: 20,
      precipitation: 0,
      terrain_type: 'urban',
      terrain_slope: 2,
      surface_roughness: 0.8,
    });

    // ── 状态 ──
    const simRunning = ref(false);
    const simResult = ref(null);
    const aiResult = ref(null);
    const aiLoading = ref(false);
    const simLoading = ref(false);
    const chemicals = ref([]);
    const currentTime = ref('--:--:--');
    const riskLevel = ref('--');
    const riskClass = ref('low');
    const fetchingWeather = ref(false);
    const fetchingTerrain = ref(false);

    // 弹窗状态
    const envModal = reactive({
      visible: false,
      type: 'all', // 'weather', 'terrain', 'all'
      address: '',
      lng: 0,
      lat: 0
    });
    const aoiRadius = ref(5000);

    // AOI配置 - 各类敏感受体
    const aoiConfig = reactive({
      school: { enabled: true, label: '学校/幼儿园', icon: '🏫', color: '#f59e0b', types: '高等院校|中学|小学|幼儿园|学校' },
      hospital: { enabled: true, label: '医院/诊所', icon: '🏥', color: '#ef4444', types: '综合医院|专科医院|诊所|急救中心' },
      shelter: { enabled: true, label: '避难场所', icon: '⛺', color: '#10b981', types: '体育馆|市民广场|公园|应急避难场所' },
      gov: { enabled: true, label: '政府机构', icon: '🏛', color: '#6366f1', types: '政府机关|公安警察|消防救援' },
      residential: { enabled: true, label: '居民社区', icon: '🏘', color: '#8b5cf6', types: '住宅区|别墅|宿舍|新村' },
      business: { enabled: true, label: '商业/超市', icon: '🏪', color: '#64748b', types: '商场|便民商店|超级市场' }
    });

    // ── 多场景 & 地图 ──
    const sceneType = ref('factory');
    const viewMode = ref('3d');      // '3d' | 'map'
    const selectedPoint = ref(null);  // { x, z } 3D坐标
    const mapCoord = ref(null);       // { lng, lat }
    let mapInstance = null;
    let mapMarker = null;
    let mapInfoWin = null;
    let mapCircles = [];

    const sceneOptions = [
      { value: 'factory', label: '化工工厂' },
      { value: 'office', label: '办公大楼' },
      { value: 'highrise', label: '高层建筑' },
      { value: 'warehouse', label: '物流仓库' },
      { value: 'chemical', label: '化工园区' },
      { value: 'open', label: '空旷场地' },
    ];

    const currentSceneLabel = computed(() => {
      const s = sceneOptions.find(o => o.value === sceneType.value);
      return s ? s.label : '';
    });

    // ── 3D & 图表实例(挂载后初始化) ──
    let scene3d = null;
    let chartMgr = null;

    // 事故类型选项
    const accidentTypes = [
      { value: 'pool_fire', label: '池火灾' },
      { value: 'jet_fire', label: '喷射火' },
      { value: 'flash_fire', label: '闪火' },
      { value: 'vce', label: '蒸气云爆炸(VCE)' },
      { value: 'bleve', label: 'BLEVE火球' },
      { value: 'heavy_gas', label: '重气扩散' },
      { value: 'light_gas', label: '轻气扩散' },
      { value: 'atomic_bomb', label: '原子弹爆炸' },
      { value: 'hydrogen_bomb', label: '氢弹爆炸' },
    ];

    const nuclearTypes = ['atomic_bomb', 'hydrogen_bomb'];
    const isNuclearType = computed(() => nuclearTypes.includes(form.accident_type));
    const burstTypeOptions = [
      { value: 'airburst', label: '空爆' },
      { value: 'surface', label: '地爆' },
    ];

    const stabilityOptions = ['A', 'B', 'C', 'D', 'E', 'F'];
    const weatherOptions = [
      { value: 'sunny', label: '晴天' },
      { value: 'cloudy', label: '多云' },
      { value: 'rainy', label: '雨天' },
      { value: 'windy', label: '大风' },
      { value: 'foggy', label: '雾天' },
      { value: 'snow', label: '雪天' },
    ];
    const terrainOptions = [
      { value: 'urban', label: '城市建成区' },
      { value: 'suburban', label: '城郊过渡区' },
      { value: 'industrial', label: '工业园区' },
      { value: 'plain', label: '平原' },
      { value: 'coastal', label: '沿海' },
      { value: 'valley', label: '山谷' },
      { value: 'mountain', label: '山地' },
      { value: 'forest', label: '林地' },
    ];
    const groundOptions = [
      { value: 'concrete', label: '混凝土' },
      { value: 'flat', label: '平整地面' },
      { value: 'rough', label: '粗糙地面' },
      { value: 'grass', label: '草地' },
      { value: 'water', label: '水面' },
    ];

    // 计算变量透传
    const activeChemHeat = computed(() => {
      const c = chemicals.value.find(x => x.id === form.chemical);
      return c && c.heat_of_combustion ? c.heat_of_combustion : 43700; // 默认汽油热值
    });
    const activeChemBurnRate = computed(() => {
      return form.ambient_temp > 300 ? 0.065 : 0.045; // 随温度浮动
    });
    const metFactors = computed(() => {
      return { windDrop: (1.0 + (form.wind_speed * 0.12)).toFixed(2) };
    });

    const displayTerrainType = computed(() => {
      const match = terrainOptions.find(opt => opt.value === form.terrain_type);
      return match ? match.label : form.terrain_type;
    });

    const displayModelName = computed(() => {
      return form.accident_type === 'heavy_gas' ? 'BM 改进重气扩散模型 (Britter-McQuaid)' : '高斯烟羽扩散模型 (Gaussian Plume)';
    });

    function applyMapEnvironmentDefaults(lng, lat) {
      form.weather_condition = 'cloudy';
      form.humidity = lat > 30 ? 68 : 58;
      form.cloud_cover = lat > 30 ? 45 : 25;
      form.precipitation = 0;
      form.terrain_type = Math.abs(lng - 139.6917) < 1 && Math.abs(lat - 35.6895) < 1 ? 'urban' : 'plain';
      form.terrain_slope = form.terrain_type === 'urban' ? 3 : 5;
      form.surface_roughness = form.terrain_type === 'urban' ? 1.2 : 0.4;
      form.ground_type = form.terrain_type === 'urban' ? 'concrete' : 'flat';
    }

    // ── 获取真实天气数据 ──
    async function fetchRealWeather() {
      if (!mapCoord.value) {
        alert('请先在地图上选点');
        return;
      }

      fetchingWeather.value = true;
      try {
        const response = await fetch(`/api/env/weather?lat=${mapCoord.value.lat}&lon=${mapCoord.value.lng}`);
        if (response.ok) {
          const data = await response.json();

          // 更新天气相关参数
          form.weather_condition = data.weather_condition;
          form.humidity = data.humidity;
          form.cloud_cover = data.cloud_cover;
          form.precipitation = data.precipitation;
          form.wind_speed = data.wind_speed;
          form.wind_direction = data.wind_direction;

          if (!fetchingTerrain.value) {
            envModal.type = 'weather';
            envModal.lng = mapCoord.value.lng;
            envModal.lat = mapCoord.value.lat;
            envModal.visible = true;
          }
          console.log('天气数据:', data);
        } else {
          console.error('获取天气数据失败:', response);
          alert('未能获取真实天气数据，使用推演预设兜底数据。');
        }
      } catch (error) {
        console.error('获取天气数据失败:', error);
        alert('未能获取真实天气数据，使用推演预设兜底数据。');
      } finally {
        fetchingWeather.value = false;
      }
    }

    // ── 获取真实地形数据 ──
    async function fetchRealTerrain() {
      if (!mapCoord.value) {
        alert('请先在地图上选点');
        return;
      }

      fetchingTerrain.value = true;
      try {
        const response = await fetch(`/api/env/terrain?lat=${mapCoord.value.lat}&lon=${mapCoord.value.lng}`);
        if (response.ok) {
          const data = await response.json();

          // 更新地形相关参数
          form.terrain_type = data.terrain_type;
          form.terrain_slope = data.slope;
          form.surface_roughness = data.surface_roughness;
          form.ground_type = data.soil_type;

          if (envModal.type === 'weather') envModal.type = 'all';
          else envModal.type = 'terrain';

          envModal.address = data.address || '';
          envModal.lng = mapCoord.value.lng;
          envModal.lat = mapCoord.value.lat;
          envModal.visible = true;

          console.log('地形数据:', data);
        } else {
          console.error('获取地形数据失败:', response);
          alert('未能获取真实地形数据，使用推演预设兜底数据。');
        }
      } catch (error) {
        console.error('获取地形数据失败:', error);
        alert('未能获取真实地形数据，使用推演预设兜底数据。');
      } finally {
        fetchingTerrain.value = false;
      }
    }

    // ── 获取全部真实环境数据 ──
    async function fetchAllEnvironment() {
      // Set type beforehand so the UI knows we're doing both
      envModal.type = 'all';
      await fetchRealWeather();
      await fetchRealTerrain();
    }

    // ── 切换场景 ──
    function switchScene() {
      scene3d?.reset();
      scene3d?.loadScene(sceneType.value);
      simResult.value = null;
      selectedPoint.value = null;
    }

    // ── 切换视图模式 ──
    function setViewMode(mode) {
      viewMode.value = mode;
      if (mode === 'map') {
        // 确保地图容器可见后再初始化地图
        nextTick(() => {
          const mapContainer = document.getElementById('map-container');
          if (mapContainer) {
            // 强制重排
            mapContainer.style.display = 'block';
            mapContainer.offsetHeight; // 触发重排
            initMap();
          } else {
            console.error('Map container not found');
          }
        });
      }
      if (mode === '3d') {
        nextTick(() => scene3d?._onResize());
      }
    }

    // ── 地图初始化(高德地图) ──
    function initMap() {
      if (mapInstance) {
        // 地图已初始化，检查是否可见
        const mapContainer = document.getElementById('map-container');
        if (mapContainer && mapContainer.style.display === 'none') {
          mapContainer.style.display = 'block';
        }
        // 强制地图重绘
        mapInstance.setSize(document.getElementById('map-container').clientWidth,
          document.getElementById('map-container').clientHeight);
        return;
      }

      const el = document.getElementById('map-container');
      if (!el || typeof AMap === 'undefined') {
        console.warn('AMap not loaded');
        return;
      }

      // 确保地图容器可见和有尺寸
      el.style.display = 'block';
      el.style.width = '100%';
      el.style.height = '100%';
      el.style.position = 'relative';

      mapInstance = new AMap.Map(el, {
        zoom: 14,
        center: [116.3974, 39.9093],  // 默认中心点(仅作为占位，立即被定位刷新)
        viewMode: '2D',
        mapStyle: 'amap://styles/dark',  // 暗色主题
        resizeEnable: true,
        pitch: 0,
        rotation: 0
      });

      // 默认兜底坐标（示例地区，作为 IP/浏览器定位全部失败时的保底）
      const FALLBACK_CENTER = [104.0665, 30.5723];

      // 封装定位函数，UI按钮也可调用
      function locateMe() {
        if (!mapInstance || !window.AMap) return;
        AMap.plugin('AMap.Geolocation', function () {
          var geo = new AMap.Geolocation({
            enableHighAccuracy: false,
            timeout: 8000,
            zoomToAccuracy: false,
            showCircle: false,
            showButton: false,
          });
          geo.getCurrentPosition(function (status, result) {
            if (status === 'complete' && result && result.position) {
              const pos = [result.position.getLng(), result.position.getLat()];
              mapInstance.setCenter(pos);
              mapInstance.setZoom(15);
              console.log('[定位] 浏览器定位成功', pos);
            } else {
              console.log('[定位] 浏览器定位失败，尝试 IP 城市定位', result);
              // IP 城市级别兜底
              geo.getCityInfo(function (cStatus, cResult) {
                if (cStatus === 'complete' && cResult && cResult.center && cResult.center.length === 2) {
                  mapInstance.setCenter(cResult.center);
                  mapInstance.setZoom(13);
                  console.log('[定位] IP城市定位成功', cResult.city);
                } else {
                  // 最终兜底：固定默认城市中心
                  mapInstance.setCenter(FALLBACK_CENTER);
                  mapInstance.setZoom(13);
                  console.warn('[定位] 所有定位方式失败，使用默认坐标');
                }
              });
            }
          });
        });
      }

      // 初始化后自动定位一次
      locateMe();
      // 暴露给模板
      window._mapLocateMe = locateMe;


      // 点击选点
      mapInstance.on('click', function (e) {
        const lng = e.lnglat.getLng();
        const lat = e.lnglat.getLat();
        mapCoord.value = { lat, lng };
        selectedPoint.value = { x: Math.round(lng * 1000) / 1000, z: Math.round(lat * 1000) / 1000 };
        applyMapEnvironmentDefaults(lng, lat);
        // 清除旧标记
        if (mapMarker) { mapInstance.remove(mapMarker); mapMarker = null; }
        if (mapInfoWin) { mapInstance.remove(mapInfoWin); mapInfoWin = null; }
        // 新标记
        mapMarker = new AMap.Marker({
          position: [lng, lat],
          content: '<div style="width:18px;height:18px;background:#ff2244;border:3px solid #fff;border-radius:50%;box-shadow:0 0 12px #ff2244;margin:-9px 0 0 -9px;"></div>',
        });
        mapMarker.setMap(mapInstance);
        // 信息窗(使用自定义DOM避免插件依赖)
        const centerMarkerId = `center-${Date.now()}`;
        mapInfoWin = new AMap.Marker({
          position: [lng, lat],
          content: `<div id="${centerMarkerId}" style="position:relative; pointer-events:none;">
            <!-- 实际悬浮显示的黑色信息框 -->
            <div class="hover-info-box" style="position:absolute; bottom:1px; left:50%; transform:translate(-50%, -10px); background:rgba(10,14,26,0.92); border:1px solid #22d3ee; color:#e2e8f0; padding:6px 10px; border-radius:4px; font-size:12px; white-space:nowrap; box-shadow:0 0 10px rgba(34,211,238,0.3); transition:opacity 0.2s, visibility 0.2s; opacity:1; visibility:visible; pointer-events:none; z-index:100;">
              <b style="color:#ff4444;">⚠ 事故中心</b><br>
              <span style="color:#94a3b8;font-size:10px">经纬度: ${lng.toFixed(6)}, ${lat.toFixed(6)}</span>
              <div class="address-hover-details" style="display:none; margin-top:4px; padding-top:4px; border-top:1px solid rgba(255,255,255,0.1); font-size:11px; color:#e2e8f0; pointer-events:none;">
                解析中...
              </div>
            </div>
            <!-- 透明的热点捕捉层覆盖在下方红点附近 -->
            <div class="hotspot" style="position:absolute; left:50%; top:25px; transform:translate(-50%, 0); width:28px; height:28px; cursor:help; pointer-events:auto; border-radius:50%;"></div>
          </div>`,
          anchor: 'center',
          offset: new AMap.Pixel(0, -32),
          zIndex: 999
        });
        mapInfoWin.setMap(mapInstance);

        // 添加 hover 事件
        setTimeout(() => {
          const dom = document.getElementById(centerMarkerId);
          if (dom) {
            const hotspot = dom.querySelector('.hotspot');
            const details = dom.querySelector('.address-hover-details');
            if (hotspot && details) {
              hotspot.onmouseenter = () => { details.style.display = 'block'; };
              hotspot.onmouseleave = () => { details.style.display = 'none'; };
            }
          }
        }, 300);

        // 尝试获取具体地址
        if (window.AMap) {
          AMap.plugin('AMap.Geocoder', function () {
            var geocoder = new AMap.Geocoder({ radius: 1000, extensions: 'all' });
            geocoder.getAddress([lng, lat], function (status, result) {
              if (status === 'complete' && result.info === 'OK') {
                const address = result.regeocode.formattedAddress;
                setTimeout(() => {
                  const dom = document.getElementById(centerMarkerId);
                  if (dom) {
                    dom.querySelector('.address-hover-details').innerHTML = address;
                  }
                }, 350);
              }
            });
          });
        }
      });

      console.log('地图初始化完成');
    }

    // ── 在地图上绘制影响范围 (含异形算法) ──
    function drawMapRiskZones(data) {
      if (!mapInstance || !mapCoord.value) {
        console.warn('drawMapRiskZones: no map or no coord');
        return;
      }
      // 清除旧覆盖物
      mapCircles.forEach(c => { try { mapInstance.remove(c); } catch (e) { } });
      mapCircles = [];
      const center = [mapCoord.value.lng, mapCoord.value.lat];

      const accType = form.accident_type || 'pool_fire';
      const windDir = form.wind_direction || 0;
      const windSpeed = form.wind_speed || 0;

      const zones = (data.risk_zones || [
        { radius: data.property_damage_radius, color: '#00ccff', label: '财产损失区', opacity: 0.12 },
        { radius: data.minor_injury_radius, color: '#ffee00', label: '轻伤区', opacity: 0.18 },
        { radius: data.serious_injury_radius, color: '#ff8800', label: '重伤区', opacity: 0.25 },
        { radius: data.death_radius, color: '#ff2222', label: '死亡区', opacity: 0.35 },
      ]).map(z => ({
        r: z.r ?? z.radius,
        color: z.color,
        label: z.label,
        fill: z.fill ?? z.opacity ?? 0.15,
      }));

      // 坐标偏移算法：将米(m)转化为经纬度增量
      const R = 6378137;
      const getOffset = (lng, lat, dx, dy) => [
        lng + (dx / (R * Math.cos((lat * Math.PI) / 180))) * (180 / Math.PI),
        lat + (dy / R) * (180 / Math.PI)
      ];

      // 计算下风向向量 (风从 windDir 来，吹向 downwindAngle)
      const downwindAngle = (windDir + 180) % 360;
      // 转化为数学平面直角坐标系角度 (0度为X轴正方向/正东，90度为Y轴正方向/正北)
      const mathAngle = (90 - downwindAngle) * (Math.PI / 180);
      // 下风向单位向量
      const dwX = Math.cos(mathAngle);
      const dwY = Math.sin(mathAngle);
      // 绘制异形/圆形区域
      zones.forEach(z => {
        if (!z.r || z.r <= 0) return;

        // 计算面积 (m²)
        // 注解：这里处理的异形扇形如果角度为120度（即1/3个圆），面积需除以3
        // 简单处理面积，如果是圆形就直接 π*r²
        let areaSqm = Math.PI * z.r * z.r;
        let areaLabel = '';
        if (areaSqm > 1000000) {
          areaLabel = (areaSqm / 1000000).toFixed(2) + ' km²';
        } else if (areaSqm > 10000) {
          areaLabel = (areaSqm / 10000).toFixed(2) + ' 万m²';
        } else {
          areaLabel = Math.round(areaSqm) + ' m²';
        }

        let path = [];
        const numPoints = 72;

        if (accType === 'jet_fire') {
          // 喷射火：扇形渲染 (Jet Fire Sector)
          const spreadRad = 45 * (Math.PI / 180); // 45度扇贝张角
          path.push(center);
          for (let i = 0; i <= 30; i++) {
            const a = mathAngle - spreadRad / 2 + (spreadRad * (i / 30));
            path.push(getOffset(center[0], center[1], z.r * Math.cos(a), z.r * Math.sin(a)));
          }
        } else if (accType === 'heavy_gas' || accType === 'light_gas') {
          // 毒气泄漏：倒水滴/羽流渲染 (Gas Plume)
          // 随风速增强，羽流越来越细长
          const widthModifier = Math.max(0.2, 1 - (windSpeed / 12));
          // 质心顺底下风向推移，使源点靠近尾部
          const shiftedCenter = getOffset(center[0], center[1], dwX * (z.r * 0.45), dwY * (z.r * 0.45));
          for (let i = 0; i < numPoints; i++) {
            const a = (i / numPoints) * Math.PI * 2;
            const ex = (z.r * 0.55) * Math.cos(a); // 长轴
            const ey = (z.r * widthModifier) * Math.sin(a); // 短轴
            // 利用旋转矩阵对上风向角旋转
            const rx = ex * Math.cos(mathAngle) - ey * Math.sin(mathAngle);
            const ry = ex * Math.sin(mathAngle) + ey * Math.cos(mathAngle);
            path.push(getOffset(shiftedCenter[0], shiftedCenter[1], rx, ry));
          }
        } else {
          // 池火/爆炸等其它事故：质心下风向漂移的圆 (Wind Drift Circle)
          // 风速越大，位移越强（最大偏移圆直径的 40%）
          const drift = z.r * Math.min(0.4, windSpeed * 0.04);
          for (let i = 0; i < numPoints; i++) {
            const a = (i / numPoints) * Math.PI * 2;
            path.push(getOffset(center[0], center[1], dwX * drift + z.r * Math.cos(a), dwY * drift + z.r * Math.sin(a)));
          }
        }

        const polygon = new AMap.Polygon({
          path: path,
          strokeColor: z.color,
          strokeWeight: 2,
          strokeOpacity: 0.9,
          fillColor: z.color,
          fillOpacity: z.fill,
          strokeStyle: 'dashed'
        });
        polygon.setMap(mapInstance);
        mapCircles.push(polygon);

        // 标签：采用径向扩散法（Radial Spread）防止重叠
        // 依据同心圆的层级索引，将文本标签向两侧扇状发散
        const idx = zones.indexOf(z);
        const radialOffsetAngle = mathAngle + (idx - 1.5) * 0.45; // 中心两侧散开
        const labelDist = z.r * 0.95; // 贴近各自圈层外侧边缘
        const labelPos = getOffset(center[0], center[1], Math.cos(radialOffsetAngle) * labelDist, Math.sin(radialOffsetAngle) * labelDist);

        const labelMarker = new AMap.Marker({
          position: labelPos,
          content: `<div style="background:rgba(10,14,26,0.85);border:1px solid ${z.color};color:${z.color};font-size:11px;padding:3px 8px;border-radius:4px;white-space:nowrap;transform:translate(-50%,-50%);pointer-events:none;box-shadow:0 0 8px rgba(0,0,0,0.6);">
              <b>${z.label}</b><br>
              <span style="font-size:10px; opacity:0.9">半径: ${z.r}m<br>面积: ${areaLabel}</span>
            </div>`,
          anchor: 'center',
        });
        labelMarker.setMap(mapInstance);
        mapCircles.push(labelMarker);
      });

      // 适配视图并微调视角
      mapInstance.setCenter(center);
      const polygons = mapCircles.filter(c => c.setPath); // 只取多边形
      if (polygons.length > 0) {
        // 放宽外边距，确保标签也能在视口内
        mapInstance.setFitView(polygons, false, [60, 60, 60, 80]);
      }

      // 执行Maintainer边敏感受体 AOI 检索
      searchAOItargets(center, aoiRadius.value || 5000);
    }

    function searchAOItargets(centerCoord, maxRadius) {
      if (!mapInstance || !window.AMap || !AMap.PlaceSearch) return;

      // 收集已启用的 AOI 类型
      const enabledTypes = Object.entries(aoiConfig).filter(([, v]) => v.enabled);
      if (enabledTypes.length === 0) return;

      const searchRadius = typeof maxRadius === 'number' && maxRadius > 0 ? maxRadius : (aoiRadius.value || 5000);
      const placedPositions = []; // 用于防止标签挤压

      enabledTypes.forEach(([key, cfg]) => {
        const placeSearch = new AMap.PlaceSearch({
          type: cfg.types,
          pageSize: 20,
          pageIndex: 1,
          autoFitView: false
        });

        placeSearch.searchNearBy('', centerCoord, searchRadius, function (status, result) {
          if (status !== 'complete' || result.info !== 'OK') return;
          const pois = result.poiList ? result.poiList.pois : [];
          console.log(`[AOI] ${cfg.label} 检索到 ${pois.length} 个`);

          pois.forEach(poi => {
            const pos = [poi.location.lng, poi.location.lat];
            const distance = Math.round(AMap.GeometryUtil.distance(centerCoord, pos));

            // 防挤压：与已绘制标点距离 < 60m 则过滤（同类型内去重）
            const tooClose = placedPositions.some(p =>
              AMap.GeometryUtil.distance(p, pos) < 60
            );
            if (tooClose) return;
            placedPositions.push(pos);

            // 距离文字分级：红/橙/黄
            const distClass = distance < searchRadius * 0.4 ? '#ef4444'
              : distance < searchRadius * 0.7 ? '#f59e0b' : '#64748b';

            // 紧凑图钉 + hover 时展开详情
            const markerId = `aoi-${key}-${Date.now()}-${Math.random()}`;
            const mkr = new AMap.Marker({
              position: pos,
              anchor: 'bottom-center',
              zIndex: 120,
              content: `
                <div id="${markerId}" class="aoi-pin" data-expanded="false"
                  style="position:relative; cursor:pointer; display:flex; flex-direction:column; align-items:center;"
                  onmouseenter="this.querySelector('.aoi-card').style.display='block'; this.dataset.expanded='true';"
                  onmouseleave="this.querySelector('.aoi-card').style.display='none'; this.dataset.expanded='false';">
                  <!-- 图钉主体 -->
                  <div style="
                    background:${cfg.color}; color:#fff;
                    border-radius:50%; width:28px; height:28px;
                    display:flex; align-items:center; justify-content:center;
                    font-size:14px; box-shadow:0 2px 8px rgba(0,0,0,0.4);
                    border:2px solid rgba(255,255,255,0.7);
                  ">${cfg.icon}</div>
                  <!-- 图钉尖 -->
                  <div style="width:0;height:0;border-left:5px solid transparent;border-right:5px solid transparent;border-top:7px solid ${cfg.color};"></div>
                  <!-- 展开卡片 (默认隐藏) -->
                  <div class="aoi-card" style="
                    display:none; position:absolute; bottom:42px; left:50%; transform:translateX(-50%);
                    background:rgba(10,14,26,0.95); border:1px solid ${cfg.color};
                    border-radius:6px; padding:6px 10px; white-space:nowrap;
                    font-size:11px; color:#e2e8f0; box-shadow:0 4px 12px rgba(0,0,0,0.6);
                    pointer-events:none; min-width:120px;
                  ">
                    <div style="font-weight:bold; color:${cfg.color}; margin-bottom:3px;">${cfg.icon} ${poi.name}</div>
                    <div style="color:#94a3b8; font-size:10px;">${cfg.label}</div>
                    <div style="color:${distClass}; margin-top:3px; font-weight:bold;">📍 距事故中心直线距离： ${distance}m</div>
                    ${poi.address ? `<div style="color:#64748b; font-size:10px; margin-top:2px;">${poi.address}</div>` : ''}
                  </div>
                </div>
              `
            });
            mkr.setMap(mapInstance);
            mapCircles.push(mkr);
          });
        });
      });
    }

    // ── 获取化学品列表 ──
    async function fetchChemicals() {
      try {
        const res = await fetch('/api/sim/chemicals');
        chemicals.value = await res.json();
      } catch (e) { console.error(e); }
    }

    let activeTaskId = null;
    let pollInterval = null;

    // ── 运行模拟 ──
    async function runSimulation() {
      simLoading.value = true;
      simRunning.value = false;
      scene3d?.reset();

      if (pollInterval) {
        clearInterval(pollInterval);
        pollInterval = null;
      }
      activeTaskId = null;

      try {
        // 确保数值类型正确(HTML input可能返回字符串)
        const _n = (v, d) => { const n = Number(v); return isNaN(n) ? d : n; };
        const payload = {
          accident_type: form.accident_type,
          chemical: form.chemical,
          leak_mass: _n(form.leak_mass, 1000),
          tank_pressure: _n(form.tank_pressure, 101325),
          ambient_pressure: _n(form.ambient_pressure, 101325),
          ambient_temp: _n(form.ambient_temp, 293),
          wind_speed: _n(form.wind_speed, 3),
          wind_direction: _n(form.wind_direction, 0),
          atmospheric_stability: form.atmospheric_stability || 'D',
          ground_type: form.ground_type || 'concrete',
          leak_diameter: _n(form.leak_diameter, 0.05),
          duration: Math.round(_n(form.duration, 600)),
          yield_kt: _n(form.yield_kt, 15),
          burst_height: _n(form.burst_height, 600),
          burst_type: form.burst_type || 'airburst',
          thermal_visibility: _n(form.thermal_visibility, 0.9),
          weather_condition: form.weather_condition || 'sunny',
          humidity: _n(form.humidity, 60),
          cloud_cover: _n(form.cloud_cover, 20),
          precipitation: _n(form.precipitation, 0),
          terrain_type: form.terrain_type || 'urban',
          terrain_slope: _n(form.terrain_slope, 2),
          surface_roughness: _n(form.surface_roughness, 0.8),
        };
        const res = await fetch('/api/sim/run', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        });
        if (!res.ok) {
          const err = await res.json().catch(() => ({}));
          console.error('API错误:', res.status, err);
          throw new Error(err.detail ? JSON.stringify(err.detail) : `服务器错误 ${res.status}`);
        }

        const data = await res.json();
        activeTaskId = data.task_id;

        // 轮询状态
        pollInterval = setInterval(pollSimulationStatus, 500);

      } catch (e) {
        console.error('启动模拟失败:', e);
        alert('启动模拟计算失败: ' + e.message);
        simLoading.value = false;
      }
    }

    async function pollSimulationStatus() {
      if (!activeTaskId) return;
      try {
        const response = await fetch(`/api/sim/status/${activeTaskId}`);
        if (!response.ok) throw new Error("状态查询请求失败");
        const data = await response.json();

        if (data.status === 'completed') {
          clearInterval(pollInterval);
          pollInterval = null;
          activeTaskId = null;
          simLoading.value = false;
          applySimulationResult(data.result);
        } else if (data.status === 'failed') {
          clearInterval(pollInterval);
          pollInterval = null;
          simLoading.value = false;
          alert("后台物理引擎计算失败: " + data.error);
          resetSimulation();
        }
        // pending/running继续等待
      } catch (err) {
        console.error("轮询异常:", err);
      }
    }

    function applySimulationResult(data) {
      simResult.value = data;

      // 更新风险等级
      updateRisk(data);

      // 3D特效(隔离错误，不影响结果显示)
      try { start3DEffects(data); } catch (e3d) { console.warn('3D特效异常:', e3d); }

      // 地图上也画
      if (viewMode.value === 'map') {
        try { drawMapRiskZones(data); } catch (em) { console.warn('地图绘制异常:', em); }
      }

      // 图表
      try { updateCharts(data); } catch (ec) { console.warn('图表更新异常:', ec); }

      simRunning.value = true;
      try { scene3d?.start(); } catch (e) { }
    }

    function updateRisk(data) {
      const dr = data.death_radius || 0;
      if (dr >= 200) { riskLevel.value = '极高'; riskClass.value = 'critical'; }
      else if (dr >= 80) { riskLevel.value = '高'; riskClass.value = 'high'; }
      else if (dr >= 30) { riskLevel.value = '中'; riskClass.value = 'medium'; }
      else { riskLevel.value = '低'; riskClass.value = 'low'; }
    }

    function start3DEffects(data) {
      const at = form.accident_type;
      // 使用当前选中的事故点(若已选点)，否则默认
      const pos = scene3d?.getAccidentPos() || { x: 0, y: 0, z: 0 };
      const envWind = { speed: Number(form.wind_speed) || 0, dir: Number(form.wind_direction) || 0 };

      if (at === 'pool_fire' || at === 'jet_fire' || at === 'flash_fire') {
        const h = Math.min(data.flame_height || data.flame_length || 15, 40);
        scene3d?.startFire(pos, 1.0, h, envWind);
      }
      if (at === 'vce') {
        scene3d?.startExplosion(pos, data.death_radius || 50);
      }
      if (at === 'bleve') {
        const h = Math.min((data.fireball_diameter || 30) / 2, 30);
        scene3d?.startFire(pos, 2.0, h, envWind);
        scene3d?.startExplosion(pos, data.death_radius || 80);
      }
      if (at === 'atomic_bomb' || at === 'hydrogen_bomb') {
        const radius = Math.min(data.death_radius || data.property_damage_radius || 5000, 8000);
        const h = Math.min((data.fireball_diameter || 300) / 8, 80);
        scene3d?.startFire(pos, 3.0, h, envWind);
        scene3d?.startExplosion(pos, radius);
      }
      if (at === 'heavy_gas' || at === 'light_gas') {
        scene3d?.startGas(pos, envWind.speed, form.chemical === '氯气' ? 2.5 : 1.0, envWind.dir);
      }

      // 风险区域
      if (data.risk_zones && data.risk_zones.length) {
        scene3d?.drawRiskZones(data.risk_zones);
      }

      // 数据标注
      scene3d?.showResultLabels(data);

      scene3d?.focusOnAccident();
    }

    function updateCharts(data) {
      if (!chartMgr) return;

      let distMap = {};
      let opts = {};
      const at = form.accident_type;

      if (['vce', 'atomic_bomb', 'hydrogen_bomb'].includes(at)) {
        if (data.overpressure_at_distances && Object.keys(data.overpressure_at_distances).length) {
          distMap = data.overpressure_at_distances;
          opts = { title: '超压量 (kPa)', yName: 'kPa', color: '#ef4444' };
        } else if (data.heat_flux_at_distances && Object.keys(data.heat_flux_at_distances).length) {
          distMap = data.heat_flux_at_distances;
          opts = { title: '热辐射强度 (kW/m²)', yName: 'kW/m²', color: '#f97316' };
        }
      } else if (['heavy_gas', 'light_gas'].includes(at)) {
        if (data.concentration_curve && Object.keys(data.concentration_curve).length) {
          distMap = data.concentration_curve;
          opts = { title: '毒气云中心线浓度 (mg/m³)', yName: 'mg/m³', color: '#10b981' };
        }
      } else {
        if (data.heat_flux_at_distances && Object.keys(data.heat_flux_at_distances).length) {
          distMap = data.heat_flux_at_distances;
          opts = { title: '热辐射强度 (kW/m²)', yName: 'kW/m²', color: '#f97316' };
        } else if (data.overpressure_at_distances && Object.keys(data.overpressure_at_distances).length) {
          distMap = data.overpressure_at_distances;
          opts = { title: '超压量 (kPa)', yName: 'kPa', color: '#ef4444' };
        }
      }

      if (Object.keys(distMap).length) {
        chartMgr.updateFluxChart('chart-flux', distMap, opts);
      }
      chartMgr.updateRadarChart('chart-radar',
        data.death_radius || 0,
        data.serious_injury_radius || 0,
        data.minor_injury_radius || 0,
        data.property_damage_radius || 0
      );
      if (data.timeline && data.timeline.length) {
        chartMgr.updateTimelineChart('chart-timeline', data.timeline);
      }
    }

    // ── 停止模拟 ──
    function stopSimulation() {
      simRunning.value = false;
      scene3d?.stop();
    }

    // ── 重置 ──
    function resetSimulation() {
      simRunning.value = false;
      simResult.value = null;
      aiResult.value = null;
      riskLevel.value = '--';
      riskClass.value = 'low';
      try { scene3d?.reset(); } catch (e) { }
      // 清地图覆盖物
      if (mapInstance) {
        mapCircles.forEach(c => { try { mapInstance.remove(c); } catch (e) { } });
        mapCircles = [];
        if (mapMarker) { try { mapInstance.remove(mapMarker); } catch (e) { } mapMarker = null; }
        if (mapInfoWin) { try { mapInstance.remove(mapInfoWin); } catch (e) { } mapInfoWin = null; }
      }
    }

    // ── AI分析 ──
    async function runAI() {
      aiLoading.value = true;
      aiResult.value = null;
      try {
        const res = await fetch('/api/ai/analyze', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            accident_type: form.accident_type,
            chemical: form.chemical,
            leak_mass: form.leak_mass,
            wind_speed: form.wind_speed,
            wind_direction: form.wind_direction,
            weather: form.weather_condition,
            humidity: form.humidity,
            precipitation: form.precipitation,
            terrain_type: form.terrain_type,
            terrain_slope: form.terrain_slope,
            surface_roughness: form.surface_roughness,
            description: '',
          }),
        });
        aiResult.value = await res.json();
      } catch (e) {
        console.error('AI分析失败:', e);
        aiResult.value = { risk_level: '未知', summary: 'AI服务暂不可用，请稍后重试', emergency_measures: [], confidence: 0 };
      } finally {
        aiLoading.value = false;
      }
    }

    // ── 时钟 ──
    function tickClock() {
      const d = new Date();
      currentTime.value = d.toLocaleTimeString('zh-CN', { hour12: false });
    }

    // ── 挂载 ──
    onMounted(async () => {
      // 初始化3D
      const container = document.getElementById('three-canvas');
      if (container) {
        scene3d = new Scene3D(container);
        // 3D选点回调
        scene3d.onPointSelect = (pt) => {
          selectedPoint.value = pt;
        };
      }

      // 初始化图表
      await nextTick();
      chartMgr = new ChartManager();
      chartMgr.initFluxChart('chart-flux');
      chartMgr.initRadarChart('chart-radar');
      chartMgr.initTimelineChart('chart-timeline');

      fetchChemicals();
      tickClock();
      setInterval(tickClock, 1000);
    });

    function fmt(v, d = 1) {
      if (v === null || v === undefined) return '--';
      return Number(v).toFixed(d);
    }

    return {
      form, accidentTypes, stabilityOptions, weatherOptions, terrainOptions, groundOptions,
      isNuclearType, burstTypeOptions,
      chemicals, simRunning, simResult, aiResult, aiLoading, simLoading,
      currentTime, riskLevel, riskClass,
      sceneType, sceneOptions, currentSceneLabel,
      viewMode, selectedPoint, mapCoord,
      fetchingWeather,
      fetchingTerrain,
      envModal,
      aoiConfig, aoiRadius, activeChemHeat, activeChemBurnRate, metFactors,
      displayTerrainType, displayModelName,
      // 方法
      switchScene, setViewMode,
      runSimulation, stopSimulation, resetSimulation, runAI,
      fetchRealWeather, fetchRealTerrain, fetchAllEnvironment,
      fmt,
    };
  },
};
