/**
 * 3D 可视化推演引擎 v2
 * 多场景支持、点击选点、数据标注、高对比度可视化
 */
class Scene3D {
  constructor(container) {
    this.container = container;
    this.scene = new THREE.Scene();
    this.clock = new THREE.Clock();
    this.fireParticles = [];
    this.gasParticles = [];
    this.riskCircles = [];
    this.labels = [];           // HTML标注元素
    this.sceneGroup = null;     // 当前场景模型组
    this.accidentMarker = null; // 事故源标记
    this.accidentPos = { x: 0, y: 0, z: 0 }; // 当前选中的事故点
    this.running = false;
    this.currentScene = 'factory';
    this.onPointSelect = null;  // 选点回调

    this._initRenderer();
    this._initCamera();
    this._initLights();
    this._initEnvironment();
    this._initRaycaster();
    this.loadScene('factory');
    this._animate();
    window.addEventListener('resize', () => this._onResize());
  }

  /* ════════ 初始化 ════════ */
  _initRenderer() {
    this.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.setSize(this.container.clientWidth, this.container.clientHeight);
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.2;
    this.renderer.outputEncoding = THREE.sRGBEncoding;
    this.container.appendChild(this.renderer.domElement);

    // 创建标注容器
    this.labelContainer = document.createElement('div');
    this.labelContainer.style.cssText = 'position:absolute;top:0;left:0;width:100%;height:100%;pointer-events:none;overflow:hidden;';
    this.container.appendChild(this.labelContainer);
  }

  _initCamera() {
    const w = this.container.clientWidth, h = this.container.clientHeight;
    this.camera = new THREE.PerspectiveCamera(50, w / h, 0.1, 5000);
    this.camera.position.set(100, 80, 120);
    this.controls = new THREE.OrbitControls(this.camera, this.renderer.domElement);
    this.controls.enableDamping = true;
    this.controls.dampingFactor = 0.08;
    this.controls.maxPolarAngle = Math.PI / 2.05;
    this.controls.target.set(0, 5, 0);
    this.controls.minDistance = 10;
    this.controls.maxDistance = 800;
  }

  _initLights() {
    this.lights = [];
    // 增强的环境光
    const ambient = new THREE.AmbientLight(0x6688aa, 0.8);
    this.scene.add(ambient);
    this.lights.push(ambient);
    // 主太阳光 - 更亮
    const sun = new THREE.DirectionalLight(0xfff4e6, 1.2);
    sun.position.set(80, 120, 60);
    sun.castShadow = true;
    sun.shadow.mapSize.set(2048, 2048);
    sun.shadow.camera.left = -250; sun.shadow.camera.right = 250;
    sun.shadow.camera.top = 250; sun.shadow.camera.bottom = -250;
    sun.shadow.camera.far = 600;
    this.scene.add(sun);
    this.lights.push(sun);
    // 补光 - 从另一侧
    const fill = new THREE.DirectionalLight(0xaaccff, 0.5);
    fill.position.set(-60, 40, -40);
    this.scene.add(fill);
    this.lights.push(fill);
    // 半球光(天地)
    const hemi = new THREE.HemisphereLight(0x88bbff, 0x445566, 0.6);
    this.scene.add(hemi);
    this.lights.push(hemi);
  }

  _initEnvironment() {
    // 天空 - 深蓝灰渐变(不要纯黑)
    this.scene.background = new THREE.Color(0x1a2332);
    this.scene.fog = new THREE.Fog(0x1a2332, 300, 1200);

    // 地面 - 更亮的灰色以提供对比
    const groundGeo = new THREE.PlaneGeometry(1200, 1200, 1, 1);
    const groundMat = new THREE.MeshStandardMaterial({
      color: 0x3a4050, roughness: 0.85, metalness: 0.05,
    });
    this.ground = new THREE.Mesh(groundGeo, groundMat);
    this.ground.rotation.x = -Math.PI / 2;
    this.ground.receiveShadow = true;
    this.ground.name = 'ground';
    this.scene.add(this.ground);

    // 高对比度网格
    const grid = new THREE.GridHelper(1200, 120, 0x22aadd, 0x2a3a4a);
    grid.position.y = 0.05;
    grid.material.opacity = 0.4;
    grid.material.transparent = true;
    this.scene.add(grid);

    // 坐标轴指示
    const axes = new THREE.AxesHelper(15);
    axes.position.set(-390, 0.1, -390);
    this.scene.add(axes);
  }

  _initRaycaster() {
    this.raycaster = new THREE.Raycaster();
    this.mouse = new THREE.Vector2();
    this.renderer.domElement.addEventListener('click', (e) => this._onCanvasClick(e));
    this.renderer.domElement.addEventListener('mousemove', (e) => this._onCanvasHover(e));
    this.renderer.domElement.style.cursor = 'crosshair';
  }

  /* ════════ 点击选点 ════════ */
  _onCanvasClick(e) {
    const rect = this.renderer.domElement.getBoundingClientRect();
    this.mouse.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
    this.mouse.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
    this.raycaster.setFromCamera(this.mouse, this.camera);
    const hits = this.raycaster.intersectObject(this.ground);
    if (hits.length > 0) {
      const p = hits[0].point;
      this.setAccidentPoint(p.x, p.z);
    }
  }

  _onCanvasHover(e) {
    const rect = this.renderer.domElement.getBoundingClientRect();
    this.mouse.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
    this.mouse.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
  }

  /** 设置事故源点 */
  setAccidentPoint(x, z) {
    this.accidentPos = { x, y: 0, z };
    // 移除旧标记
    if (this.accidentMarker) this.scene.remove(this.accidentMarker);
    // 创建新标记 - 红色发光柱+脉冲环
    const markerGroup = new THREE.Group();
    // 竖直红线
    const lineGeo = new THREE.CylinderGeometry(0.15, 0.15, 30, 8);
    const lineMat = new THREE.MeshBasicMaterial({ color: 0xff2244, transparent: true, opacity: 0.8 });
    const line = new THREE.Mesh(lineGeo, lineMat);
    line.position.y = 15;
    markerGroup.add(line);
    // 底部脉冲环
    const ringGeo = new THREE.RingGeometry(1.5, 2.2, 32);
    const ringMat = new THREE.MeshBasicMaterial({ color: 0xff2244, transparent: true, opacity: 0.6, side: THREE.DoubleSide });
    const ring = new THREE.Mesh(ringGeo, ringMat);
    ring.rotation.x = -Math.PI / 2;
    ring.position.y = 0.2;
    markerGroup.add(ring);
    // 发光点
    const dotGeo = new THREE.SphereGeometry(0.8, 16, 16);
    const dotMat = new THREE.MeshBasicMaterial({ color: 0xff4466 });
    const dot = new THREE.Mesh(dotGeo, dotMat);
    dot.position.y = 0.8;
    markerGroup.add(dot);
    // 点光源
    const light = new THREE.PointLight(0xff2244, 1.5, 30);
    light.position.y = 2;
    markerGroup.add(light);

    markerGroup.position.set(x, 0, z);
    markerGroup.userData = { type: 'marker', ring, elapsed: 0 };
    this.scene.add(markerGroup);
    this.accidentMarker = markerGroup;

    // 回调通知
    if (this.onPointSelect) {
      this.onPointSelect({ x: Math.round(x * 10) / 10, z: Math.round(z * 10) / 10 });
    }
  }

  /* ════════ 多场景系统 ════════ */
  loadScene(sceneId) {
    // 清除旧场景
    if (this.sceneGroup) {
      this.scene.remove(this.sceneGroup);
    }
    this.currentScene = sceneId;
    this.sceneGroup = new THREE.Group();
    this.sceneGroup.name = 'scene_' + sceneId;

    switch (sceneId) {
      case 'factory': this._buildFactory(); break;
      case 'office': this._buildOffice(); break;
      case 'highrise': this._buildHighrise(); break;
      case 'warehouse': this._buildWarehouse(); break;
      case 'chemical': this._buildChemicalPlant(); break;
      case 'open': break; // 空旷场地，无建筑
    }

    this.scene.add(this.sceneGroup);
    this._resetCamera(sceneId);
  }

  _resetCamera(sceneId) {
    const presets = {
      factory: { pos: [160, 110, 180], target: [0, 5, 0] },
      office: { pos: [22, 14, 28], target: [0, 1.5, 0] },
      highrise: { pos: [18, 10, 22], target: [0, 1.5, 0] },
      warehouse: { pos: [150, 90, 160], target: [0, 5, 0] },
      chemical: { pos: [180, 120, 200], target: [0, 5, 0] },
      open: { pos: [120, 70, 120], target: [0, 0, 0] },
    };
    const p = presets[sceneId] || presets.factory;
    this.camera.position.set(...p.pos);
    this.controls.target.set(...p.target);
  }

  // ── 化工工厂(大型) ──
  _buildFactory() {
    const g = this.sceneGroup;
    // 主厂房
    this._addBox(g, 40, 16, 28, 0x7788aa, 0, 8, 0);
    this._addBox(g, 42, 1.2, 30, 0x556677, 0, 16.6, 0);
    for (let w = -16; w <= 16; w += 5) {
      this._addBox(g, 3, 4, 0.2, 0x3388bb, w, 10, 14.2);
      this._addBox(g, 3, 4, 0.2, 0x3388bb, w, 10, -14.2);
    }
    // 副厂房A
    this._addBox(g, 28, 10, 20, 0x6a7a8a, -50, 5, 20);
    this._addBox(g, 30, 0.8, 22, 0x556677, -50, 10.4, 20);
    // 副厂房B
    this._addBox(g, 24, 12, 18, 0x7080a0, 55, 6, -25);
    this._addBox(g, 26, 0.8, 20, 0x556677, 55, 12.4, -25);
    // 储罐区(5个)
    for (let i = 0; i < 5; i++) {
      const tx = -30 + i * 15;
      this._addCylinder(g, 5.5, 14, 0x8899bb, tx, 7, -40);
      this._addCylinder(g, 5.8, 0.8, 0x99aacc, tx, 14.4, -40);
      this._addCylinder(g, 5.6, 0.5, 0xdd6644, tx, 11, -40);
    }
    // 球罐(2个)
    this._addSphere(g, 8, 0x8899bb, 45, 8, -40);
    this._addSphere(g, 6, 0x8899bb, 65, 6, -40);
    for (let a = 0; a < 4; a++) {
      this._addCylinder(g, 0.5, 8, 0x778899, 45 + Math.cos(a * 1.57) * 5, 0, -40 + Math.sin(a * 1.57) * 5);
      this._addCylinder(g, 0.4, 6, 0x778899, 65 + Math.cos(a * 1.57) * 4, 0, -40 + Math.sin(a * 1.57) * 4);
    }
    // 管廊
    for (let x = -35; x <= 50; x += 6) this._addCylinder(g, 0.3, 10, 0x99aabb, x, 5, -25);
    this._addPipe(g, [-35, 10, -25], [50, 10, -25], 0.5, 0xaabbcc);
    this._addPipe(g, [-35, 9, -25], [50, 9, -25], 0.5, 0xaabbcc);
    // 烟囱(2根)
    this._addCylinder(g, 2, 30, 0x778888, 25, 15, 8);
    this._addCylinder(g, 2.5, 2.5, 0x887766, 25, 30.5, 8);
    this._addCylinder(g, 1.8, 24, 0x778888, -55, 12, -10);
    this._addCylinder(g, 2.2, 2, 0x887766, -55, 24.5, -10);
    // 冷却塔(2个)
    this._addCoolingTower(g, 60, 0, 35);
    this._addCoolingTower(g, 80, 0, 25);
    // 控制室
    this._addBox(g, 14, 5, 10, 0xaabbcc, -70, 2.5, -30);
    this._addBox(g, 15, 0.4, 11, 0x889999, -70, 5.2, -30);
    // 门卫室
    this._addBox(g, 6, 4, 5, 0xaabbcc, -90, 2, 0);
    // 停车场(多辆车)
    for (let i = 0; i < 6; i++) {
      this._addBox(g, 4, 1.6, 2, 0x556688 + i * 0x111100, -75 + i * 7, 0.8, 20);
    }
    // 道路
    this._addBox(g, 200, 0.05, 8, 0x555555, 0, 0.03, 55);
    this._addBox(g, 8, 0.05, 120, 0x555555, -85, 0.03, 0);
    // 围墙(大范围)
    this._addBox(g, 200, 3.5, 0.4, 0x667788, 0, 1.75, -60);
    this._addBox(g, 200, 3.5, 0.4, 0x667788, 0, 1.75, 65);
    this._addBox(g, 0.4, 3.5, 125, 0x667788, -100, 1.75, 2.5);
    this._addBox(g, 0.4, 3.5, 125, 0x667788, 100, 1.75, 2.5);
    // 标识牌
    this._addSignPost(g, -60, 0, -55, '危险区域', 0xff4444);
    this._addSignPost(g, 60, 0, -55, '安全通道', 0x44cc44);
    this._addSignPost(g, 0, 0, 60, '消防通道', 0xffaa00);
  }

  // ── 办公大楼(室内场景) ──
  _buildOffice() {
    const g = this.sceneGroup;
    // 地板
    this._addBox(g, 36, 0.3, 24, 0x8899aa, 0, 0, 0);
    // 天花板
    this._addBox(g, 36, 0.2, 24, 0xccddee, 0, 3.5, 0);
    // 外墙(留窗口)
    this._addBox(g, 36, 3.2, 0.25, 0xbbccdd, 0, 1.75, 12);
    this._addBox(g, 36, 3.2, 0.25, 0xbbccdd, 0, 1.75, -12);
    this._addBox(g, 0.25, 3.2, 24, 0xbbccdd, -18, 1.75, 0);
    this._addBox(g, 0.25, 3.2, 24, 0xbbccdd, 18, 1.75, 0);
    // 窗户(蓝色玻璃透光)
    for (let w = -14; w <= 14; w += 5) {
      this._addBox(g, 3.5, 2, 0.08, 0x4499dd, w, 2.0, 12.2);
      this._addBox(g, 3.5, 2, 0.08, 0x4499dd, w, 2.0, -12.2);
    }
    // 走廊隔墙
    this._addBox(g, 36, 3, 0.2, 0xaabbcc, 0, 1.65, 4);
    // 走廊门洞(留3个口)
    this._addBox(g, 3, 3, 0.22, 0x8899aa, -10, 1.65, 4); // 门色深
    this._addBox(g, 3, 3, 0.22, 0x8899aa, 0, 1.65, 4);
    this._addBox(g, 3, 3, 0.22, 0x8899aa, 10, 1.65, 4);
    // 办公区隔断(4个工位组)
    for (let col = -12; col <= 12; col += 8) {
      this._addBox(g, 0.1, 1.3, 4, 0x7799bb, col, 0.8, 8);
      this._addBox(g, 4, 0.1, 0.1, 0x7799bb, col + 2, 1.3, 8);
    }
    // 办公桌(8张)
    for (let col = -13; col <= 11; col += 8) {
      for (let row = 6; row <= 10; row += 4) {
        this._addBox(g, 3, 0.08, 1.5, 0x997755, col + 2, 0.75, row);
        // 显示器
        this._addBox(g, 0.8, 0.6, 0.08, 0x222222, col + 2, 1.2, row - 0.5);
        // 椅子
        this._addBox(g, 0.8, 0.08, 0.8, 0x334466, col + 2, 0.45, row + 1.2);
        this._addCylinder(g, 0.08, 0.45, 0x555555, col + 2, 0.22, row + 1.2);
      }
    }
    // 会议室(右侧)
    this._addBox(g, 0.2, 3, 7, 0xaabbcc, 10, 1.65, -8);
    this._addBox(g, 8, 0.2, 0.2, 0xaabbcc, 14, 1.65, -4.5);
    // 会议桌
    this._addBox(g, 5, 0.08, 2.5, 0x886644, 14, 0.75, -8);
    // 会议椅(6把)
    for (let i = 0; i < 3; i++) {
      this._addBox(g, 0.7, 0.08, 0.7, 0x334466, 12.5 + i * 1.5, 0.45, -6.8);
      this._addBox(g, 0.7, 0.08, 0.7, 0x334466, 12.5 + i * 1.5, 0.45, -9.2);
    }
    // 前台/接待区(左前)
    this._addBox(g, 4, 1.1, 1.2, 0x667799, -14, 0.55, -6);
    // 文件柜(靠墙)
    for (let i = 0; i < 4; i++) {
      this._addBox(g, 1.2, 2, 0.6, 0x778888, -17 + i * 1.5, 1, -11);
    }
    // 饮水机
    this._addBox(g, 0.5, 1.4, 0.4, 0xddddee, 16, 0.7, -11);
    // 消防栓
    this._addBox(g, 0.6, 0.8, 0.2, 0xff3333, 17.6, 1.5, 0);
    // 天花板灯(荧光灯管)
    for (let lx = -12; lx <= 12; lx += 8) {
      this._addBox(g, 4, 0.06, 0.3, 0xeeeeff, lx, 3.35, 0);
      this._addBox(g, 4, 0.06, 0.3, 0xeeeeff, lx, 3.35, 8);
      this._addBox(g, 4, 0.06, 0.3, 0xeeeeff, lx, 3.35, -8);
    }
  }

  // ── 高层建筑(室内场景 - 楼层大堂) ──
  _buildHighrise() {
    const g = this.sceneGroup;
    // 地板(大理石纹)
    this._addBox(g, 30, 0.3, 20, 0x99aabb, 0, 0, 0);
    // 天花板
    this._addBox(g, 30, 0.2, 20, 0xccddee, 0, 3.8, 0);
    // 外墙(玻璃幕墙)
    this._addBox(g, 30, 3.5, 0.2, 0xaabbcc, 0, 1.9, 10);
    this._addBox(g, 30, 3.5, 0.2, 0xaabbcc, 0, 1.9, -10);
    this._addBox(g, 0.2, 3.5, 20, 0xaabbcc, -15, 1.9, 0);
    this._addBox(g, 0.2, 3.5, 20, 0xaabbcc, 15, 1.9, 0);
    // 大落地窗
    for (let w = -12; w <= 12; w += 4) {
      this._addBox(g, 3, 2.8, 0.06, 0x4499dd, w, 1.8, 10.15);
      this._addBox(g, 3, 2.8, 0.06, 0x4499dd, w, 1.8, -10.15);
    }
    // 电梯间(中央核心筒)
    this._addBox(g, 0.2, 3.5, 5, 0x99aabb, -3, 1.9, -3);
    this._addBox(g, 0.2, 3.5, 5, 0x99aabb, 3, 1.9, -3);
    this._addBox(g, 6, 3.5, 0.2, 0x99aabb, 0, 1.9, -5.5);
    // 电梯门(2扇)
    this._addBox(g, 1.8, 2.6, 0.1, 0x778899, -1.2, 1.45, -0.5);
    this._addBox(g, 1.8, 2.6, 0.1, 0x778899, 1.2, 1.45, -0.5);
    // 楼梯间(左侧)
    this._addBox(g, 0.2, 3.5, 6, 0x99aabb, -8, 1.9, -6);
    this._addBox(g, 4, 0.2, 0.2, 0x99aabb, -10, 1.9, -3);
    for (let s = 0; s < 6; s++) {
      this._addBox(g, 2.5, 0.12, 0.4, 0x889999, -10, 0.3 + s * 0.5, -4 - s * 0.5);
    }
    // 右侧办公区域
    // 工位隔断
    for (let r = 0; r < 2; r++) {
      for (let c = 0; c < 3; c++) {
        const bx = 7 + c * 3, bz = 3 + r * 4;
        this._addBox(g, 2.2, 0.06, 1, 0x997755, bx, 0.74, bz);
        this._addBox(g, 0.6, 0.5, 0.06, 0x222233, bx, 1.1, bz - 0.3);
        this._addBox(g, 0.6, 0.06, 0.6, 0x334466, bx, 0.42, bz + 0.8);
      }
    }
    // 左侧休息区
    this._addBox(g, 3, 0.5, 1.2, 0x556677, -12, 0.25, 5);
    this._addBox(g, 3, 0.5, 1.2, 0x556677, -12, 0.25, 7.5);
    this._addBox(g, 1.5, 0.5, 1.5, 0x778888, -12, 0.25, 6.25);
    // 前台
    this._addBox(g, 5, 1.1, 1.5, 0x667799, 0, 0.55, 6);
    // 消防设施
    this._addBox(g, 0.5, 0.7, 0.15, 0xff3333, 14.7, 1.5, 0);
    this._addBox(g, 0.5, 0.7, 0.15, 0xff3333, -14.7, 1.5, 0);
    // 天花板灯
    for (let lx = -10; lx <= 10; lx += 5) {
      for (let lz = -6; lz <= 6; lz += 6) {
        this._addBox(g, 2.5, 0.05, 0.25, 0xeeeeff, lx, 3.65, lz);
      }
    }
    // 盆栽
    this._addCylinder(g, 0.4, 0.5, 0x886644, 13, 0.25, 8);
    this._addSphere(g, 0.6, 0x448833, 13, 0.8, 8);
    this._addCylinder(g, 0.4, 0.5, 0x886644, -13, 0.25, 8);
    this._addSphere(g, 0.6, 0x448833, -13, 0.8, 8);
  }

  // ── 物流仓库(大型) ──
  _buildWarehouse() {
    const g = this.sceneGroup;
    // 主仓库A
    this._addBox(g, 60, 10, 35, 0x99aabb, 0, 5, 0);
    for (let i = -28; i <= 28; i += 2) {
      const h = Math.sqrt(Math.max(0, 400 - (i * 0.7) ** 2)) * 0.25;
      this._addBox(g, 2.2, 0.5, 36, 0x7788aa, i, 10 + h, 0);
    }
    // 卷帘门(4个)
    for (let i = -20; i <= 20; i += 13) {
      this._addBox(g, 8, 7, 0.3, 0x556677, i, 3.5, 17.7);
    }
    // 主仓库B
    this._addBox(g, 45, 9, 30, 0x889aab, -65, 4.5, 10);
    this._addBox(g, 47, 0.6, 32, 0x7788aa, -65, 9.3, 10);
    // 仓库C(冷库)
    this._addBox(g, 30, 8, 25, 0x88aacc, 55, 4, -25);
    this._addBox(g, 32, 0.6, 27, 0x7799bb, 55, 8.3, -25);
    // 货架(主仓库内，多排)
    for (let r = -25; r <= 25; r += 8) {
      this._addBox(g, 1, 8, 30, 0x887766, r, 4, 0);
      // 货物(彩色箱子)
      for (let h = 1; h <= 6; h += 2.5) {
        this._addBox(g, 0.8, 2, 2, 0xbb8844 + r * 0x010101, r + 0.8, h, -8 + Math.random() * 16);
        this._addBox(g, 0.8, 2, 2, 0x8888bb + r * 0x010100, r - 0.8, h, -4 + Math.random() * 12);
      }
    }
    // 装卸平台
    this._addBox(g, 80, 1.2, 8, 0xaabbcc, 0, 0.6, 22);
    this._addBox(g, 50, 1.2, 8, 0xaabbcc, -65, 0.6, 28);
    // 叉车(3台)
    this._addBox(g, 2.5, 2.2, 3.5, 0xddaa44, 25, 1.1, 23);
    this._addBox(g, 2.5, 2.2, 3.5, 0xddaa44, -10, 1.1, 23);
    this._addBox(g, 2.5, 2.2, 3.5, 0xcc9933, -55, 1.1, 29);
    // 货车(2辆)
    this._addBox(g, 8, 3.5, 3, 0x5566aa, 35, 1.75, 28);
    this._addBox(g, 5, 4, 3, 0x5566aa, 39.5, 3.5, 28);
    this._addBox(g, 8, 3.5, 3, 0x667799, -40, 1.75, 35);
    // 办公附楼
    this._addBox(g, 15, 6, 10, 0xaabbcc, 60, 3, 20);
    this._addBox(g, 16, 0.4, 11, 0x889999, 60, 6.2, 20);
    // 道路
    this._addBox(g, 180, 0.05, 10, 0x555555, 0, 0.03, 40);
    this._addBox(g, 10, 0.05, 90, 0x555555, 85, 0.03, 0);
    // 围墙
    this._addBox(g, 190, 3, 0.4, 0x667788, 0, 1.5, -50);
    this._addBox(g, 190, 3, 0.4, 0x667788, 0, 1.5, 50);
    this._addBox(g, 0.4, 3, 100, 0x667788, -95, 1.5, 0);
    this._addBox(g, 0.4, 3, 100, 0x667788, 95, 1.5, 0);
    // 标识
    this._addSignPost(g, -90, 0, 0, '入口', 0x44cc44);
    this._addSignPost(g, 0, 0, -45, '禁止烟火', 0xff4444);
  }

  // ── 化工园区(大型) ──
  _buildChemicalPlant() {
    const g = this.sceneGroup;
    // 反应塔/精馏塔(5座)
    for (let i = 0; i < 5; i++) {
      const tx = -40 + i * 20;
      this._addCylinder(g, 3, 22, 0x8899aa, tx, 11, -50);
      this._addCylinder(g, 3.5, 1.5, 0x99aabb, tx, 22.5, -50);
      this._addCylinder(g, 0.6, 6, 0xaabbcc, tx, 16, -47);
    }
    // 换热器(卧式)
    for (let i = 0; i < 4; i++) {
      const hx = -30 + i * 22;
      this._addCylinder(g, 2, 8, 0x99aabb, hx, 2, -35);
      const m = this._addCylinder(g, 2, 8, 0x99aabb, hx, 2, -35);
      if (m) m.rotation.z = Math.PI / 2;
    }
    // 大型储罐群(3行4列)
    for (let r = 0; r < 3; r++) {
      for (let c = 0; c < 4; c++) {
        const sx = -40 + c * 25, sz = 15 + r * 25;
        this._addCylinder(g, 7, 12, 0x8899bb, sx, 6, sz);
        this._addCylinder(g, 7.3, 0.6, 0x99aacc, sx, 12.3, sz);
        this._addCylinder(g, 7.15, 0.5, 0xee5533, sx, 9, sz);
        // 围堤
        this._addBox(g, 18, 1, 0.3, 0x778888, sx, 0.5, sz - 8);
        this._addBox(g, 18, 1, 0.3, 0x778888, sx, 0.5, sz + 8);
      }
    }
    // 球罐(3个)
    for (let i = 0; i < 3; i++) {
      const bx = 50 + i * 20;
      this._addSphere(g, 8, 0x8899bb, bx, 8, -45);
      for (let a = 0; a < 4; a++) {
        this._addCylinder(g, 0.5, 8, 0x778899, bx + Math.cos(a * 1.57) * 5, 0, -45 + Math.sin(a * 1.57) * 5);
      }
    }
    // 控制中心
    this._addBox(g, 20, 6, 14, 0xaabbcc, 70, 3, 20);
    this._addBox(g, 21, 0.5, 15, 0x889999, 70, 6.25, 20);
    for (let w = 62; w <= 78; w += 4) {
      this._addBox(g, 2.5, 2.5, 0.15, 0x3388bb, w, 3, 27.2);
    }
    // 消防站
    this._addBox(g, 12, 5, 8, 0xcc4444, -70, 2.5, 30);
    // 管廊(双层)
    for (let x = -50; x <= 60; x += 6) {
      this._addCylinder(g, 0.35, 12, 0x99aabb, x, 6, -25);
    }
    this._addPipe(g, [-50, 12, -25], [60, 12, -25], 0.6, 0xbbccdd);
    this._addPipe(g, [-50, 11, -25], [60, 11, -25], 0.5, 0xaabbcc);
    this._addPipe(g, [-50, 10, -25], [60, 10, -25], 0.4, 0x99aabb);
    // 火炬塔(2座)
    this._addCylinder(g, 1, 40, 0xaaaaaa, -60, 20, -50);
    this._addSphere(g, 2, 0xff6622, -60, 41, -50);
    this._addCylinder(g, 0.8, 32, 0xaaaaaa, 90, 16, -50);
    this._addSphere(g, 1.5, 0xff6622, 90, 33, -50);
    // 冷却塔(2座)
    this._addCoolingTower(g, 80, 0, 50);
    this._addCoolingTower(g, 100, 0, 40);
    // 道路网
    this._addBox(g, 220, 0.05, 8, 0x555555, 10, 0.03, -10);
    this._addBox(g, 220, 0.05, 8, 0x555555, 10, 0.03, 75);
    this._addBox(g, 8, 0.05, 150, 0x555555, -80, 0.03, 10);
    this._addBox(g, 8, 0.05, 150, 0x555555, 100, 0.03, 10);
    // 围墙(大园区)
    this._addBox(g, 240, 3.5, 0.5, 0x667788, 10, 1.75, -65);
    this._addBox(g, 240, 3.5, 0.5, 0x667788, 10, 1.75, 85);
    this._addBox(g, 0.5, 3.5, 150, 0x667788, -110, 1.75, 10);
    this._addBox(g, 0.5, 3.5, 150, 0x667788, 120, 1.75, 10);
    // 标识牌
    this._addSignPost(g, -70, 0, -60, '危险区域', 0xff4444);
    this._addSignPost(g, 70, 0, 80, '安全集合点', 0x44cc44);
    this._addSignPost(g, 0, 0, -60, '禁止烟火', 0xffaa00);
  }

  /* ════════ 模型构建辅助 ════════ */
  _addBox(group, w, h, d, color, x, y, z) {
    const m = new THREE.Mesh(
      new THREE.BoxGeometry(w, h, d),
      new THREE.MeshStandardMaterial({ color, roughness: 0.6, metalness: 0.15 })
    );
    m.position.set(x, y, z);
    m.castShadow = true; m.receiveShadow = true;
    group.add(m);
    return m;
  }

  _addCylinder(group, r, h, color, x, y, z) {
    const m = new THREE.Mesh(
      new THREE.CylinderGeometry(r, r, h, 24),
      new THREE.MeshStandardMaterial({ color, roughness: 0.45, metalness: 0.2 })
    );
    m.position.set(x, y, z);
    m.castShadow = true; m.receiveShadow = true;
    group.add(m);
    return m;
  }

  _addSphere(group, r, color, x, y, z) {
    const m = new THREE.Mesh(
      new THREE.SphereGeometry(r, 24, 24),
      new THREE.MeshStandardMaterial({ color, roughness: 0.35, metalness: 0.25 })
    );
    m.position.set(x, y, z);
    m.castShadow = true;
    group.add(m);
    return m;
  }

  _addPipe(group, from, to, radius, color) {
    const dir = new THREE.Vector3(to[0] - from[0], to[1] - from[1], to[2] - from[2]);
    const len = dir.length();
    const m = new THREE.Mesh(
      new THREE.CylinderGeometry(radius, radius, len, 8),
      new THREE.MeshStandardMaterial({ color, roughness: 0.5, metalness: 0.3 })
    );
    const mid = new THREE.Vector3((from[0] + to[0]) / 2, (from[1] + to[1]) / 2, (from[2] + to[2]) / 2);
    m.position.copy(mid);
    m.lookAt(new THREE.Vector3(...to));
    m.rotateX(Math.PI / 2);
    group.add(m);
  }

  _addCoolingTower(group, x, y, z) {
    const pts = [];
    for (let i = 0; i <= 20; i++) {
      const t = i / 20;
      const r = 6 - 2.5 * Math.sin(t * Math.PI * 0.7);
      pts.push(new THREE.Vector2(r, t * 20));
    }
    const geo = new THREE.LatheGeometry(pts, 24);
    const mat = new THREE.MeshStandardMaterial({ color: 0x8899aa, roughness: 0.7, side: THREE.DoubleSide });
    const m = new THREE.Mesh(geo, mat);
    m.position.set(x, y, z);
    m.castShadow = true;
    group.add(m);
  }

  _addWall(group) {
    const wallColor = 0x667788;
    const L = 55;
    this._addBox(group, L * 2, 3, 0.4, wallColor, 0, 1.5, -40);
    this._addBox(group, L * 2, 3, 0.4, wallColor, 0, 1.5, 40);
    this._addBox(group, 0.4, 3, L * 2, wallColor, -55, 1.5, 0);
    this._addBox(group, 0.4, 3, L * 2, wallColor, 55, 1.5, 0);
  }

  _addSignPost(group, x, y, z, text, color) {
    // 立柱
    this._addCylinder(group, 0.15, 4, 0xaaaaaa, x, 2, z);
    // 牌子
    this._addBox(group, 4, 2, 0.2, color, x, 4.5, z);
  }

  /* ════════ 数据标注系统 ════════ */
  /** 在3D场景中添加HTML标注 */
  addLabel(worldPos, text, color = '#22d3ee', className = '') {
    const el = document.createElement('div');
    el.className = 'scene-label ' + className;
    el.innerHTML = text;
    el.style.cssText = `
      position:absolute; pointer-events:none;
      background:rgba(10,14,26,0.85); border:1px solid ${color};
      color:${color}; padding:3px 8px; border-radius:3px;
      font-size:11px; font-family:'JetBrains Mono',monospace;
      white-space:nowrap; transform:translate(-50%,-100%);
      box-shadow:0 0 8px ${color}40;
    `;
    this.labelContainer.appendChild(el);
    const labelObj = { el, worldPos: new THREE.Vector3(worldPos.x, worldPos.y, worldPos.z) };
    this.labels.push(labelObj);
    return labelObj;
  }

  clearLabels() {
    this.labels.forEach(l => l.el.remove());
    this.labels = [];
  }

  _updateLabels() {
    const w = this.container.clientWidth, h = this.container.clientHeight;
    this.labels.forEach(l => {
      const v = l.worldPos.clone().project(this.camera);
      const x = (v.x * 0.5 + 0.5) * w;
      const y = (-v.y * 0.5 + 0.5) * h;
      if (v.z < 1 && x > -50 && x < w + 50 && y > -50 && y < h + 50) {
        l.el.style.left = x + 'px';
        l.el.style.top = y + 'px';
        l.el.style.display = 'block';
      } else {
        l.el.style.display = 'none';
      }
    });
  }

  /** 显示模拟结果标注 */
  showResultLabels(result) {
    this.clearLabels();
    const p = this.accidentPos;
    // 事故源标注
    let typeName = {
      pool_fire: '池火灾', jet_fire: '喷射火', flash_fire: '闪火',
      vce: '蒸气云爆炸', bleve: 'BLEVE', heavy_gas: '重气扩散', light_gas: '轻气扩散'
    }[result.accident_type] || result.accident_type;
    this.addLabel({ x: p.x, y: 25, z: p.z },
      `<b>⚠ ${typeName}</b>`, '#ff4444', 'label-danger');

    // 各半径标注
    const scale = 0.15;
    if (result.death_radius > 0) {
      const r = result.death_radius * scale;
      this.addLabel({ x: p.x + r, y: 1, z: p.z },
        `死亡半径 ${result.death_radius.toFixed(1)}m`, '#ff4444');
    }
    if (result.serious_injury_radius > 0) {
      const r = result.serious_injury_radius * scale;
      this.addLabel({ x: p.x, y: 1, z: p.z + r },
        `重伤半径 ${result.serious_injury_radius.toFixed(1)}m`, '#ff8800');
    }
    if (result.minor_injury_radius > 0) {
      const r = result.minor_injury_radius * scale;
      this.addLabel({ x: p.x - r, y: 1, z: p.z },
        `轻伤半径 ${result.minor_injury_radius.toFixed(1)}m`, '#ffcc00');
    }
    if (result.flame_height) {
      this.addLabel({ x: p.x, y: Math.min(result.flame_height, 35), z: p.z },
        `火焰高度 ${result.flame_height.toFixed(1)}m`, '#ff6622');
    }
    if (result.fireball_diameter) {
      this.addLabel({ x: p.x, y: Math.min(result.fireball_diameter * 0.4, 40), z: p.z + 5 },
        `火球直径 ${result.fireball_diameter.toFixed(1)}m`, '#ff8844');
    }
  }

  /* ════════ 特效系统 ════════ */

  startFire(pos, intensity = 1.0, height = 15, envWind = { speed: 0, dir: 0 }) {
    pos = pos || this.accidentPos;
    const count = Math.floor(800 * intensity);
    const geo = new THREE.BufferGeometry();
    const positions = new Float32Array(count * 3);
    const colors = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      positions[i * 3] = pos.x + (Math.random() - 0.5) * 5;
      positions[i * 3 + 1] = pos.y + Math.random() * height;
      positions[i * 3 + 2] = pos.z + (Math.random() - 0.5) * 5;
      const t = Math.random();
      colors[i * 3] = 1;
      colors[i * 3 + 1] = 0.3 + 0.65 * (1 - t);
      colors[i * 3 + 2] = 0.08 * (1 - t);
    }
    geo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
    geo.setAttribute('color', new THREE.BufferAttribute(colors, 3));
    const mat = new THREE.PointsMaterial({
      size: 0.7, vertexColors: true, transparent: true, opacity: 0.9,
      blending: THREE.AdditiveBlending, depthWrite: false,
    });
    const points = new THREE.Points(geo, mat);

    // 将度数转为弧度，并基于正北0度调整到数学标准角系
    const currentAngle = (90 - envWind.dir) * Math.PI / 180;
    const wx = Math.cos(currentAngle);
    const wz = -Math.sin(currentAngle); // Three.js Z轴与屏幕反向，负值向北

    points.userData = { origin: pos, height, intensity, type: 'fire', windSpeed: envWind.speed, wx, wz };
    this.scene.add(points);
    this.fireParticles.push(points);
    // 火光
    const light = new THREE.PointLight(0xff6622, intensity * 4, height * 6);
    light.position.set(pos.x, pos.y + height * 0.4, pos.z);
    this.scene.add(light);
    points.userData.light = light;
    // 烟雾
    this._addSmoke(pos, height, envWind.speed, wx, wz);
  }

  _addSmoke(pos, height, windSpeed = 0, wx = 0, wz = 0) {
    const count = 400;
    const geo = new THREE.BufferGeometry();
    const positions = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      positions[i * 3] = pos.x + (Math.random() - 0.5) * 6;
      positions[i * 3 + 1] = pos.y + height * 0.6 + Math.random() * height * 0.8;
      positions[i * 3 + 2] = pos.z + (Math.random() - 0.5) * 6;
    }
    geo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
    const mat = new THREE.PointsMaterial({
      size: 2.5, color: 0x445566, transparent: true, opacity: 0.25,
      blending: THREE.NormalBlending, depthWrite: false,
    });
    const smoke = new THREE.Points(geo, mat);
    smoke.userData = { origin: pos, height, type: 'smoke', windSpeed, wx, wz };
    this.scene.add(smoke);
    this.fireParticles.push(smoke);
  }

  startGas(pos, windSpeed = 3, density = 1.0, windDir = 0) {
    pos = pos || this.accidentPos;
    // 使用更高密度的粒子进行体积云渲染
    const count = 3000;
    const geo = new THREE.BufferGeometry();
    const positions = new Float32Array(count * 3);
    const velocities = new Float32Array(count * 3);

    for (let i = 0; i < count; i++) {
      positions[i * 3] = pos.x + (Math.random() - 0.5) * 6;
      positions[i * 3 + 1] = pos.y + Math.random() * 4;
      positions[i * 3 + 2] = pos.z + (Math.random() - 0.5) * 6;

      velocities[i * 3] = (Math.random() - 0.5) * 0.4;
      velocities[i * 3 + 1] = Math.random() * 0.2;
      velocities[i * 3 + 2] = (Math.random() - 0.5) * 0.4;
    }
    geo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
    geo.setAttribute('velocity', new THREE.BufferAttribute(velocities, 3));

    const isHeavy = density > 1.3;
    const mat = new THREE.PointsMaterial({
      size: 2.5,
      color: isHeavy ? 0x55ee55 : 0x55bbff,
      transparent: true,
      opacity: 0.2, // 降低单点不透明度，靠堆叠积聚
      blending: THREE.NormalBlending,
      depthWrite: false, // 关键优化：解除深度排序负担
    });

    // 将度数转为弧度
    const currentAngle = (90 - windDir) * Math.PI / 180;
    const wx = Math.cos(currentAngle);
    const wz = -Math.sin(currentAngle);

    const points = new THREE.Points(geo, mat);
    points.userData = { origin: pos, windSpeed, density, elapsed: 0, type: 'gas', isHeavy, wx, wz };
    this.scene.add(points);
    this.gasParticles.push(points);
  }

  startExplosion(pos, maxRadius = 50) {
    pos = pos || this.accidentPos;
    const ringGeo = new THREE.RingGeometry(0.1, 1, 64);
    const ringMat = new THREE.MeshBasicMaterial({
      color: 0xff8800, transparent: true, opacity: 0.7, side: THREE.DoubleSide,
    });
    const ring = new THREE.Mesh(ringGeo, ringMat);
    ring.rotation.x = -Math.PI / 2;
    ring.position.set(pos.x, 0.5, pos.z);
    ring.userData = { maxRadius, speed: 60, type: 'shockwave' };
    this.scene.add(ring);
    this.fireParticles.push(ring);
    this.startFire(pos, 2.5, 28);
    const flash = new THREE.PointLight(0xffffcc, 15, 300);
    flash.position.set(pos.x, 15, pos.z);
    this.scene.add(flash);
    setTimeout(() => this.scene.remove(flash), 500);
  }

  drawRiskZones(zones) {
    this.clearRiskZones();
    const p = this.accidentPos;
    zones.forEach(z => {
      const scale = 0.15;
      const r = z.radius * scale;
      // 外环
      const ringGeo = new THREE.RingGeometry(r - 0.4, r + 0.1, 64);
      const ringMat = new THREE.MeshBasicMaterial({
        color: z.color, transparent: true, opacity: (z.opacity || 0.3) + 0.1, side: THREE.DoubleSide,
      });
      const ring = new THREE.Mesh(ringGeo, ringMat);
      ring.rotation.x = -Math.PI / 2;
      ring.position.set(p.x, 0.2, p.z);
      this.scene.add(ring);
      this.riskCircles.push(ring);
      // 填充
      const fillGeo = new THREE.CircleGeometry(r, 64);
      const fillMat = new THREE.MeshBasicMaterial({
        color: z.color, transparent: true, opacity: (z.opacity || 0.3) * 0.3, side: THREE.DoubleSide,
      });
      const fill = new THREE.Mesh(fillGeo, fillMat);
      fill.rotation.x = -Math.PI / 2;
      fill.position.set(p.x, 0.12, p.z);
      this.scene.add(fill);
      this.riskCircles.push(fill);
    });
  }

  clearRiskZones() {
    this.riskCircles.forEach(m => this.scene.remove(m));
    this.riskCircles = [];
  }

  /* ════════ 动画循环 ════════ */
  _animate() {
    requestAnimationFrame(() => this._animate());
    const dt = this.clock.getDelta();
    this.controls.update();

    // 标记脉冲动画
    if (this.accidentMarker && this.accidentMarker.userData.ring) {
      this.accidentMarker.userData.elapsed += dt;
      const s = 1 + 0.3 * Math.sin(this.accidentMarker.userData.elapsed * 3);
      this.accidentMarker.userData.ring.scale.set(s, s, 1);
    }

    if (this.running) {
      this._updateFire(dt);
      this._updateGas(dt);
      this._updateExplosion(dt);
    }

    this._updateLabels();
    this.renderer.render(this.scene, this.camera);
  }

  _updateFire(dt) {
    this.fireParticles.forEach(p => {
      if (p.userData.type === 'fire') {
        const pos = p.geometry.attributes.position;
        const arr = pos.array;
        const o = p.userData.origin;
        const H = p.userData.height;
        const ws = p.userData.windSpeed || 0;
        const wx = p.userData.wx || 0;
        const wz = p.userData.wz || 0;

        // 风速抑制火焰向上走势的强度 (压平效应)
        const verticalSuppression = Math.max(1.0, 1.0 + ws * 0.1);

        for (let i = 0; i < arr.length; i += 3) {
          // 上升偏移受到压制
          arr[i + 1] += ((0.12 + Math.random() * 0.3) * H / 10 / verticalSuppression) * dt * 60;

          // 在风力驱动下的横向拉伸/漂移 (速度与高度呈抛物线相关)
          const currentH = Math.max(0, arr[i + 1] - o.y);
          const windDriftFactor = (currentH / H) * ws * 0.12;

          arr[i] += (wx * windDriftFactor + (Math.random() - 0.5) * 0.18) * dt * 60;
          arr[i + 2] += (wz * windDriftFactor + (Math.random() - 0.5) * 0.18) * dt * 60;

          if (arr[i + 1] > o.y + H) {
            arr[i] = o.x + (Math.random() - 0.5) * 4;
            arr[i + 1] = o.y;
            arr[i + 2] = o.z + (Math.random() - 0.5) * 4;
          }
        }
        pos.needsUpdate = true;
        if (p.userData.light) {
          p.userData.light.intensity = p.userData.intensity * 4 * (0.7 + Math.random() * 0.6);
        }
      }
      if (p.userData.type === 'smoke') {
        const pos = p.geometry.attributes.position;
        const arr = pos.array;
        const o = p.userData.origin;
        const H = p.userData.height;
        const ws = p.userData.windSpeed || 0;
        const wx = p.userData.wx || 0;
        const wz = p.userData.wz || 0;

        for (let i = 0; i < arr.length; i += 3) {
          arr[i + 1] += (0.04 + Math.random() * 0.06) * dt * 60;

          // 烟雾随风的飘逸更加明显，不受火焰本身约束
          arr[i] += (wx * ws * 0.15 + (Math.random() - 0.5) * 0.08) * dt * 60;
          arr[i + 2] += (wz * ws * 0.15 + (Math.random() - 0.5) * 0.08) * dt * 60;

          if (arr[i + 1] > o.y + H * 2) {
            arr[i] = o.x + (Math.random() - 0.5) * 6;
            arr[i + 1] = o.y + H * 0.6;
            arr[i + 2] = o.z + (Math.random() - 0.5) * 6;
          }
        }
        pos.needsUpdate = true;
      }
    });
  }

  _updateGas(dt) {
    this.gasParticles.forEach(p => {
      p.userData.elapsed += dt;
      const pos = p.geometry.attributes.position;
      const arr = pos.array;
      const ws = p.userData.windSpeed;
      const wx = p.userData.wx || 0;
      const wz = p.userData.wz || 0;
      const heavy = p.userData.isHeavy;

      for (let i = 0; i < arr.length; i += 3) {
        // 大面积羽流，随风主导
        arr[i] += (wx * ws * 0.12 + (Math.random() - 0.5) * 0.35) * dt * 60;
        arr[i + 1] += ((heavy ? -0.025 : 0.025) + (Math.random() - 0.5) * 0.06) * dt * 60;
        arr[i + 2] += (wz * ws * 0.12 + (Math.random() - 0.5) * 0.35) * dt * 60;

        if (arr[i + 1] < 0) arr[i + 1] = 0.1;
      }
      pos.needsUpdate = true;
      p.material.opacity = Math.max(0.05, 0.4 - p.userData.elapsed * 0.003);
    });
  }

  _updateExplosion(dt) {
    this.fireParticles.forEach(p => {
      if (p.userData.type !== 'shockwave') return;
      const s = p.scale.x + p.userData.speed * dt;
      if (s < p.userData.maxRadius * 0.15) {
        p.scale.set(s, s, s);
        p.material.opacity = Math.max(0, 0.7 - s / (p.userData.maxRadius * 0.15));
      }
    });
  }

  /* ════════ 控制 ════════ */
  start() { this.running = true; }
  stop() { this.running = false; }

  reset() {
    this.running = false;
    this.fireParticles.forEach(p => {
      if (p.userData && p.userData.light) this.scene.remove(p.userData.light);
      this.scene.remove(p);
    });
    this.fireParticles = [];
    this.gasParticles.forEach(p => this.scene.remove(p));
    this.gasParticles = [];
    this.clearRiskZones();
    this.clearLabels();
  }

  _onResize() {
    const w = this.container.clientWidth, h = this.container.clientHeight;
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
    this.renderer.setSize(w, h);
  }

  focusOnAccident(pos) {
    pos = pos || this.accidentPos;
    this.controls.target.set(pos.x, pos.y + 5, pos.z);
    this.camera.position.set(pos.x + 50, 35, pos.z + 60);
  }

  getAccidentPos() {
    return this.accidentPos;
  }
}
