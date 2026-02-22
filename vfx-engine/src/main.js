import './style.css'
import * as THREE from 'three'

// 1. Scene Setup
const scene = new THREE.Scene()
scene.fog = new THREE.FogExp2(0x000000, 0.002)

const camera = new THREE.PerspectiveCamera(
  75,
  window.innerWidth / window.innerHeight,
  0.1,
  1000
)
camera.position.z = 50

const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true })
renderer.setSize(window.innerWidth, window.innerHeight)
renderer.setPixelRatio(window.devicePixelRatio)
renderer.setClearColor(0x000000, 1)
document.body.appendChild(renderer.domElement)

// 2. Create the Quantum Particle Grid
const particleCount = 50000
const geometry = new THREE.BufferGeometry()
const positions = new Float32Array(particleCount * 3)
const originalPositions = new Float32Array(particleCount * 3)
const colors = new Float32Array(particleCount * 3)
const colorObj = new THREE.Color()

for (let i = 0; i < particleCount; i += 1) {
  const x = (Math.random() - 0.5) * 200
  const y = (Math.random() - 0.5) * 200
  const z = (Math.random() - 0.5) * 100

  positions[i * 3] = x
  positions[i * 3 + 1] = y
  positions[i * 3 + 2] = z

  originalPositions[i * 3] = x
  originalPositions[i * 3 + 1] = y
  originalPositions[i * 3 + 2] = z

  colorObj.setHSL(0.6, 1.0, Math.random() * 0.5 + 0.1)
  colors[i * 3] = colorObj.r
  colors[i * 3 + 1] = colorObj.g
  colors[i * 3 + 2] = colorObj.b
}

geometry.setAttribute('position', new THREE.BufferAttribute(positions, 3))
geometry.setAttribute('color', new THREE.BufferAttribute(colors, 3))

const material = new THREE.PointsMaterial({
  size: 0.3,
  vertexColors: true,
  blending: THREE.AdditiveBlending,
  transparent: true,
  opacity: 0.8
})

const particleSystem = new THREE.Points(geometry, material)
scene.add(particleSystem)

// 3. WebSocket Connection to Python AI
let handPos = new THREE.Vector3(0, 0, 0)
let handDetected = false

const ws = new WebSocket('ws://localhost:8765')
ws.onmessage = (event) => {
  const data = JSON.parse(event.data)
  handDetected = data.detected

  if (handDetected) {
    const palm = data.landmarks[9]
    handPos.x = (palm.x - 0.5) * 100
    handPos.y = -(palm.y - 0.5) * 100
    handPos.z = palm.z * -100 + 20
  }
}

// 4. The Render Loop
const clock = new THREE.Clock()

function animate() {
  requestAnimationFrame(animate)
  const time = clock.getElapsedTime()
  const posAttribute = geometry.attributes.position
  const currentPositions = posAttribute.array

  for (let i = 0; i < particleCount; i += 1) {
    const i3 = i * 3

    let px = originalPositions[i3]
    let py = originalPositions[i3 + 1]
    let pz = originalPositions[i3 + 2]

    px += Math.sin(time * 0.5 + py * 0.05) * 2.0
    py += Math.cos(time * 0.5 + px * 0.05) * 2.0

    if (handDetected) {
      const dx = px - handPos.x
      const dy = py - handPos.y
      const dz = pz - handPos.z
      const dist = Math.sqrt(dx * dx + dy * dy + dz * dz)

      const effectRadius = 40
      if (dist < effectRadius) {
        const force = (effectRadius - dist) / effectRadius
        px -= dx * force * 0.1
        py -= dy * force * 0.1
        pz -= dz * force * 0.1

        const angle = force * 0.2
        const newX =
          handPos.x +
          Math.cos(angle) * (px - handPos.x) -
          Math.sin(angle) * (py - handPos.y)
        const newY =
          handPos.y +
          Math.sin(angle) * (px - handPos.x) +
          Math.cos(angle) * (py - handPos.y)

        px = newX
        py = newY
      }
    }

    currentPositions[i3] += (px - currentPositions[i3]) * 0.1
    currentPositions[i3 + 1] += (py - currentPositions[i3 + 1]) * 0.1
    currentPositions[i3 + 2] += (pz - currentPositions[i3 + 2]) * 0.1
  }

  posAttribute.needsUpdate = true
  particleSystem.rotation.y = Math.sin(time * 0.1) * 0.2

  renderer.render(scene, camera)
}

window.addEventListener('resize', () => {
  camera.aspect = window.innerWidth / window.innerHeight
  camera.updateProjectionMatrix()
  renderer.setSize(window.innerWidth, window.innerHeight)
})

animate()
