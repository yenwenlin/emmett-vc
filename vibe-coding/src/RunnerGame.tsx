import { useEffect, useRef, useState } from 'react'

type Vector2 = { x: number; y: number }

const clamp = (value: number, min: number, max: number) => Math.max(min, Math.min(max, value))

const laneCount = 3
const laneIndexToX = (laneIndex: number, playWidth: number) => {
  const laneWidth = playWidth / laneCount
  return Math.round((laneIndex + 0.5) * laneWidth)
}

// Perspective helpers for a faux 3rd-person look
const horizonY = 100
const vanishingXFor = (playWidth: number) => Math.round(playWidth / 2)
const clamp01 = (v: number) => Math.max(0, Math.min(1, v))
const perspectiveT = (y: number, playHeight: number) => clamp01((y - horizonY) / (playHeight - horizonY))
const laneCenterAtY = (laneIndex: number, y: number, playWidth: number, playHeight: number) => {
  const base = laneIndexToX(laneIndex, playWidth)
  const vx = vanishingXFor(playWidth)
  const t = perspectiveT(y, playHeight)
  return Math.round(vx + (base - vx) * t)
}
const scaleAtY = (y: number, playHeight: number) => {
  const t = perspectiveT(y, playHeight)
  return 0.35 + 0.65 * t // small at horizon, full size at bottom
}

export default function RunnerGame() {
  const containerRef = useRef<HTMLDivElement | null>(null)
  const canvasRef = useRef<HTMLCanvasElement | null>(null)
  const animationRef = useRef<number | null>(null)
  const lastTimeRef = useRef<number>(0)

  const [isRunning, setIsRunning] = useState<boolean>(true)
  const [isPaused, setIsPaused] = useState<boolean>(false)
  const [score, setScore] = useState<number>(0)
  const scoreRef = useRef<number>(0)
  const distanceRef = useRef<number>(0) // accumulated distance in pixels
  const [highScore, setHighScore] = useState<number>(() => {
    const stored = localStorage.getItem('runner_highscore')
    return stored ? Number(stored) : 0
  })
  const highScoreRef = useRef<number>(0)
  const lastHundredsRef = useRef<number>(0)
  type FlashState = 'idle' | 'on' | 'off'
  const flashStateRef = useRef<FlashState>('idle')
  const flashTimerRef = useRef<number>(0)
  const flashCyclesDoneRef = useRef<number>(0)

  // Game state
  const playerLaneRef = useRef<number>(1)
  const playerYRef = useRef<number>(0) // vertical offset from ground
  const playerVyRef = useRef<number>(0)
  // Sliding removed

  type Obstacle = {
    laneIndex: number
    y: number
    kind: 'block'
    width: number
    height: number
    color: string
  }

  const obstaclesRef = useRef<Obstacle[]>([])
  const spawnTimerRef = useRef<number>(0)

  // Dimensions in logical pixels (will be scaled for device pixel ratio)
  const logicalWidth = 360
  const logicalHeight = 640

  const resetGame = () => {
    playerLaneRef.current = 1
    playerYRef.current = 0
    playerVyRef.current = 0
    // no slide state
    obstaclesRef.current = []
    spawnTimerRef.current = 0
    scoreRef.current = 0
    distanceRef.current = 0
    lastHundredsRef.current = 0
    flashStateRef.current = 'idle'
    flashTimerRef.current = 0
    flashCyclesDoneRef.current = 0
    setScore(0)
    setIsRunning(true)
    setIsPaused(false)
  }

  // Keep refs in sync with state for use in the canvas loop
  useEffect(() => {
    scoreRef.current = score
  }, [score])
  useEffect(() => {
    highScoreRef.current = highScore
  }, [highScore])

  // Resize canvas to container with devicePixelRatio scaling
  useEffect(() => {
    const canvas = canvasRef.current!
    const container = containerRef.current!

    const resize = () => {
      const dpr = Math.max(1, Math.floor(window.devicePixelRatio || 1))
      const containerWidth = container.clientWidth || logicalWidth
      const maxWidth = Math.min(containerWidth, logicalWidth)
      const aspect = logicalHeight / logicalWidth
      const cssWidth = maxWidth
      const cssHeight = Math.round(cssWidth * aspect)

      canvas.style.width = cssWidth + 'px'
      canvas.style.height = cssHeight + 'px'
      canvas.width = Math.round(cssWidth * dpr)
      canvas.height = Math.round(cssHeight * dpr)
    }

    resize()
    const ro = new ResizeObserver(resize)
    ro.observe(container)
    window.addEventListener('orientationchange', resize)
    return () => {
      ro.disconnect()
      window.removeEventListener('orientationchange', resize)
    }
  }, [])

  // Input handlers: keyboard and touch (swipe)
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (!isRunning) {
        if (e.key === ' ' || e.key === 'Enter') {
          resetGame()
        }
        return
      }
      if (e.key === 'p' || e.key === 'P' || e.key === 'Escape') {
        setIsPaused(prev => !prev)
        return
      }
      if (isPaused) return
      if (e.key === 'ArrowLeft' || e.key === 'a') moveLane(-1)
      if (e.key === 'ArrowRight' || e.key === 'd') moveLane(1)
      // jump/slide disabled
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [isRunning, isPaused])

  const touchStartRef = useRef<Vector2 | null>(null)
  useEffect(() => {
    const canvas = canvasRef.current!
    const onTouchStart = (e: TouchEvent) => {
      if (!isRunning) {
        resetGame()
        return
      }
      if (isPaused) return
      const t = e.touches[0]
      touchStartRef.current = { x: t.clientX, y: t.clientY }
    }
    const onTouchEnd = (e: TouchEvent) => {
      if (touchStartRef.current == null) return
      const t = e.changedTouches[0]
      const delta: Vector2 = { x: t.clientX - touchStartRef.current.x, y: t.clientY - touchStartRef.current.y }
      const ax = Math.abs(delta.x)
      const ay = Math.abs(delta.y)
      const threshold = 24
      if (ax > ay) {
        if (delta.x > threshold) moveLane(1)
        else if (delta.x < -threshold) moveLane(-1)
      }
      touchStartRef.current = null
    }
    canvas.addEventListener('touchstart', onTouchStart)
    canvas.addEventListener('touchend', onTouchEnd)
    return () => {
      canvas.removeEventListener('touchstart', onTouchStart)
      canvas.removeEventListener('touchend', onTouchEnd)
    }
  }, [isRunning, isPaused])

  const moveLane = (delta: number) => {
    playerLaneRef.current = clamp(playerLaneRef.current + delta, 0, laneCount - 1)
  }
  // jump/slide disabled

  // Main game loop
  useEffect(() => {
    const canvas = canvasRef.current!
    const ctx = canvas.getContext('2d')!

    const run = (t: number) => {
      if (lastTimeRef.current === 0) lastTimeRef.current = t
      const dtMs = t - lastTimeRef.current
      const dt = dtMs / 1000
      lastTimeRef.current = t

      step(dt)
      draw(ctx)

      if (animationRef.current != null) animationRef.current = requestAnimationFrame(run)
    }

    animationRef.current = requestAnimationFrame(run)
    return () => {
      if (animationRef.current != null) cancelAnimationFrame(animationRef.current)
      animationRef.current = null
    }
  }, [])

  // Stop/start RAF when paused/resumed
  useEffect(() => {
    const canvas = canvasRef.current
    const ctx = canvas?.getContext('2d') || null
    const loopActive = animationRef.current != null
    if ((isPaused || !isRunning) && loopActive) {
      cancelAnimationFrame(animationRef.current!)
      animationRef.current = null
      if (ctx) draw(ctx)
    } else if (!isPaused && isRunning && !loopActive && ctx) {
      lastTimeRef.current = 0
      const run = (t: number) => {
        if (lastTimeRef.current === 0) lastTimeRef.current = t
        const dtMs = t - lastTimeRef.current
        const dt = dtMs / 1000
        lastTimeRef.current = t
        step(dt)
        draw(ctx)
        if (animationRef.current != null) animationRef.current = requestAnimationFrame(run)
      }
      animationRef.current = requestAnimationFrame(run)
    }
  }, [isPaused, isRunning])

  const step = (dt: number) => {
    if (!isRunning || isPaused) return

    // Difficulty scaling
    const speed = 220 + Math.min(380, scoreRef.current) // pixels per second obstacle speed
    const gravity = 900 // px/s^2

    // Player physics (upward-positive height)
    if (playerYRef.current > 0 || playerVyRef.current > 0) {
      playerYRef.current = playerYRef.current + playerVyRef.current * dt
      playerVyRef.current = playerVyRef.current - gravity * dt
      if (playerYRef.current <= 0) {
        playerYRef.current = 0
        playerVyRef.current = 0
      }
    }
    // no slide state to update

    // Spawn obstacles
    spawnTimerRef.current -= dt
    if (spawnTimerRef.current <= 0) {
      const laneIndex = Math.floor(Math.random() * laneCount)
      const kind: Obstacle['kind'] = 'block'
      const width = Math.round((logicalWidth / laneCount) * 0.6)
      const baseHeight = kind === 'block' ? 28 : 20
      const height = baseHeight
      const color = kind === 'block' ? '#ffcc00' : '#ff5e5e'
      obstaclesRef.current.push({ laneIndex, y: -40, kind, width, height, color })
      // Faster spawns as distance increases
      spawnTimerRef.current = 0.9 - Math.min(0.6, distanceRef.current / 4000)
    }

    // Move obstacles and accumulate distance
    distanceRef.current += speed * dt
    for (const ob of obstaclesRef.current) {
      ob.y += speed * dt
    }
    // Remove off-screen
    obstaclesRef.current = obstaclesRef.current.filter(o => o.y < logicalHeight + 80)

    // Scoring based on distance traveled
    const distanceScore = Math.floor(distanceRef.current / 10)
    if (distanceScore !== scoreRef.current) {
      scoreRef.current = distanceScore
      setScore(distanceScore)
      const hundreds = Math.floor(distanceScore / 100)
      if (hundreds > lastHundredsRef.current) {
        lastHundredsRef.current = hundreds
        flashStateRef.current = 'on'
        flashTimerRef.current = 0
        flashCyclesDoneRef.current = 0
      }
    }

    // Flashing state machine: on/off three times
    if (flashStateRef.current !== 'idle') {
      flashTimerRef.current += dt
      const onDur = 0.12
      const offDur = 0.12
      if (flashStateRef.current === 'on' && flashTimerRef.current >= onDur) {
        flashStateRef.current = 'off'
        flashTimerRef.current = 0
      } else if (flashStateRef.current === 'off' && flashTimerRef.current >= offDur) {
        flashCyclesDoneRef.current += 1
        if (flashCyclesDoneRef.current >= 3) {
          flashStateRef.current = 'idle'
        } else {
          flashStateRef.current = 'on'
        }
        flashTimerRef.current = 0
      }
    }

    // Collisions
    const laneWidth = logicalWidth / laneCount
    const playerBaseY = logicalHeight - 120 // ground baseline for player
    const basePlayerWidth = Math.round(laneWidth * 0.5)
    const playerHeightStanding = 90
    const basePlayerHeight = playerHeightStanding
    const playerScale = scaleAtY(playerBaseY, logicalHeight)
    const playerWidth = Math.max(6, Math.round(basePlayerWidth * playerScale))
    const playerHeight = Math.max(6, Math.round(basePlayerHeight * playerScale))
    const playerCenterX = laneCenterAtY(playerLaneRef.current, playerBaseY, logicalWidth, logicalHeight)
    const playerX = Math.round(playerCenterX - playerWidth / 2)
    const playerY = Math.round(playerBaseY - playerHeight - Math.round(playerYRef.current * playerScale))

    for (const ob of obstaclesRef.current) {
      if (ob.laneIndex !== playerLaneRef.current) continue
      const obY = Math.round(ob.y)
      const s = scaleAtY(obY, logicalHeight)
      const obW = Math.max(6, Math.round(ob.width * s))
      const obH = Math.max(6, Math.round(ob.height * s))
      const obCenterX = laneCenterAtY(ob.laneIndex, obY, logicalWidth, logicalHeight)
      const obX = Math.round(obCenterX - obW / 2)

      // Axis overlap on X (same lane should already align, but keep tolerance)
      const xOverlaps = !(playerX + playerWidth < obX || playerX > obX + obW)
      if (!xOverlaps) continue

      const playerFeet = playerY + playerHeight

      if (ob.kind === 'block') {
        // Full rect test, then require meaningful penetration to count as a hit
        const intersects = !(playerX + playerWidth < obX || playerX > obX + obW || playerY + playerHeight < obY || playerY > obY + obH)
        if (!intersects) continue
        const clearance = 12 + (playerVyRef.current > 0 ? 10 : 0)
        // Positive => player's feet are above obstacle top (safe)
        const feetAboveTop = obY + clearance - playerFeet
        // Negative penetration depth (how much feet are below the top)
        const penetration = -feetAboveTop
        const penetrationThreshold = 10 // must sink by at least 10px to count as real hit
        if (penetration <= penetrationThreshold) continue
        endGame()
        if (!isRunning) break
      }

      // no bar obstacles anymore
    }
  }

  const endGame = () => {
    setIsRunning(false)
    setIsPaused(false)
    setHighScore(prev => {
      const newHigh = Math.max(prev, scoreRef.current)
      localStorage.setItem('runner_highscore', String(newHigh))
      return newHigh
    })
  }

  const draw = (ctx: CanvasRenderingContext2D) => {
    const dpr = Math.max(1, Math.floor(window.devicePixelRatio || 1))
    const scaleX = (ctx.canvas.width / dpr) / logicalWidth
    const scaleY = (ctx.canvas.height / dpr) / logicalHeight
    const scale = Math.min(scaleX, scaleY)

    ctx.save()
    ctx.scale(dpr * scale, dpr * scale)

    // Clear
    ctx.fillStyle = '#141414'
    ctx.fillRect(0, 0, logicalWidth, logicalHeight)

    // Sky and ground gradient
    const sky = ctx.createLinearGradient(0, 0, 0, logicalHeight)
    sky.addColorStop(0, '#0e0e12')
    sky.addColorStop(1, '#141414')
    ctx.fillStyle = sky
    ctx.fillRect(0, 0, logicalWidth, logicalHeight)

    // Road as trapezoid with converging lane lines
    const laneWidth = logicalWidth / laneCount
    const vx = vanishingXFor(logicalWidth)
    const roadTopHalf = Math.round(laneWidth)
    const roadBottomHalf = Math.round(logicalWidth * 0.45)
    // Road polygon
    ctx.fillStyle = '#1b1b1b'
    ctx.beginPath()
    ctx.moveTo(vx - roadTopHalf, horizonY)
    ctx.lineTo(vx + roadTopHalf, horizonY)
    ctx.lineTo(Math.round(logicalWidth / 2 + roadBottomHalf), logicalHeight)
    ctx.lineTo(Math.round(logicalWidth / 2 - roadBottomHalf), logicalHeight)
    ctx.closePath()
    ctx.fill()

    // Lane markers converging
    ctx.strokeStyle = '#3a3a3a'
    ctx.lineWidth = 2
    ctx.setLineDash([10, 10])
    for (let i = 1; i < laneCount; i++) {
      const bottomX = i * laneWidth
      ctx.beginPath()
      ctx.moveTo(vx, horizonY)
      ctx.lineTo(bottomX, logicalHeight)
      ctx.stroke()
    }
    ctx.setLineDash([])

    // Player
    const playerBaseY = logicalHeight - 120
    const basePlayerWidth = Math.round(laneWidth * 0.5)
    const playerHeightStanding = 90
    const basePlayerHeight = playerHeightStanding
    const pScale = scaleAtY(playerBaseY, logicalHeight)
    const playerWidth = Math.max(6, Math.round(basePlayerWidth * pScale))
    const playerHeight = Math.max(6, Math.round(basePlayerHeight * pScale))
    const pCenterX = laneCenterAtY(playerLaneRef.current, playerBaseY, logicalWidth, logicalHeight)
    const playerX = Math.round(pCenterX - playerWidth / 2)
    const playerY = Math.round(playerBaseY - playerHeight - Math.round(playerYRef.current * pScale))

    // Player with flash glow when active
    if (flashStateRef.current === 'on') {
      ctx.save()
      ctx.shadowColor = '#ffd54a'
      ctx.shadowBlur = 20
      ctx.fillStyle = '#ffff66'
      ctx.fillRect(playerX, playerY, playerWidth, playerHeight)
      ctx.restore()
    } else {
      ctx.fillStyle = '#61dafb'
      ctx.fillRect(playerX, playerY, playerWidth, playerHeight)
    }

    // Obstacles
    for (const ob of obstaclesRef.current) {
      const y = Math.round(ob.y)
      const s = scaleAtY(y, logicalHeight)
      const w = Math.max(6, Math.round(ob.width * s))
      const h = Math.max(6, Math.round(ob.height * s))
      const cX = laneCenterAtY(ob.laneIndex, y, logicalWidth, logicalHeight)
      const x = Math.round(cX - w / 2)
      ctx.fillStyle = ob.color
      ctx.fillRect(x, y, w, h)
    }

    // HUD
    ctx.fillStyle = '#ffffff'
    ctx.font = '16px system-ui, -apple-system, Segoe UI, Roboto, Helvetica, Arial'
    ctx.fillText(`Score: ${scoreRef.current}`, 12, 24)
    ctx.fillText(`High: ${highScoreRef.current || highScore}`, logicalWidth - 120, 24)

    if (!isRunning) {
      ctx.fillStyle = 'rgba(0,0,0,0.5)'
      ctx.fillRect(0, 0, logicalWidth, logicalHeight)
      ctx.fillStyle = '#ffffff'
      ctx.font = 'bold 24px system-ui, -apple-system, Segoe UI, Roboto, Helvetica, Arial'
      ctx.textAlign = 'center'
      ctx.fillText('Game Over', logicalWidth / 2, logicalHeight / 2 - 20)
      ctx.font = '16px system-ui, -apple-system, Segoe UI, Roboto, Helvetica, Arial'
      ctx.fillText('Tap or press Space/Enter to restart', logicalWidth / 2, logicalHeight / 2 + 10)
      ctx.textAlign = 'left'
    }

    if (isPaused && isRunning) {
      ctx.fillStyle = 'rgba(0,0,0,0.5)'
      ctx.fillRect(0, 0, logicalWidth, logicalHeight)
      ctx.fillStyle = '#ffffff'
      ctx.font = 'bold 24px system-ui, -apple-system, Segoe UI, Roboto, Helvetica, Arial'
      ctx.textAlign = 'center'
      ctx.fillText('Paused', logicalWidth / 2, logicalHeight / 2 - 20)
      ctx.font = '16px system-ui, -apple-system, Segoe UI, Roboto, Helvetica, Arial'
      ctx.fillText('Press P/Esc or tap to resume', logicalWidth / 2, logicalHeight / 2 + 10)
      ctx.textAlign = 'left'
    }

    ctx.restore()
  }

  return (
    <div ref={containerRef} style={{ width: '100%', maxWidth: logicalWidth, margin: '0 auto' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 8 }}>
        <button onClick={() => setIsPaused(p => !p)} style={{ padding: '6px 10px' }}>
          {isPaused ? '繼續' : '暫停'}
        </button>
        <button onClick={resetGame} style={{ padding: '6px 10px' }}>重新開始</button>
      </div>
      <canvas ref={canvasRef} style={{ display: 'block', background: '#141414', borderRadius: 8 }} />
      <div style={{ marginTop: 12, fontSize: 12, color: '#888' }}>
        Swipe or use arrow/WASD keys. Left/Right=Change lane. P/Esc=Pause
      </div>
    </div>
  )
}


