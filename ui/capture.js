'use strict'
// Decode on the user's device. The server receives bounded RGBA frames only.
class Capture {
  constructor(video, config, recognize, reset, report) {
    this.video = video
    this.config = config
    this.recognize = recognize
    this.reset = reset
    this.report = report
    this.generation = 0
    this.canvas = document.createElement('canvas')
    this.canvas.width = config.width
    this.canvas.height = config.height
    this.ctx = this.canvas.getContext('2d', {willReadFrequently:true})
    document.getElementById('file').onchange = event => {
      const file = event.target.files[0]
      event.target.value = ''
      if (file) this.open(file)
    }
    document.getElementById('cancel').onclick = () => this.fail('Turn cancelled.')
    window.addEventListener('pagehide', () => this.clear())
  }

  stop() {
    clearTimeout(this.deadline)
    cancelAnimationFrame(this.handle)
    this.video.onended = this.video.onerror = this.video.onloadedmetadata = null
    this.video.pause()
    this.video.controls = true
    this.ctx.clearRect(0, 0, this.config.width, this.config.height)
  }

  clear() {
    this.generation++
    this.stop()
    if (this.url) URL.revokeObjectURL(this.url)
    this.url = null
    this.frames = []
    this.last = -Infinity
    this.video.removeAttribute('src')
    this.video.load()
    document.getElementById('cancel').hidden = true
  }

  fail(message) {
    this.clear()
    this.reset('Choose a new turn.')
    this.report(message)
  }

  open(file) {
    this.clear()
    const generation = this.generation
    this.reset('Reading video…')
    if (file.size > 64 * 1024 * 1024) return this.fail('Choose a video under 64 MiB.')
    const video = this.video
    video.controls = false
    document.getElementById('cancel').hidden = false
    video.onerror = () => this.fail('This browser could not decode the video.')
    video.onloadedmetadata = async () => {
      if (!Number.isFinite(video.duration) || video.duration > 10) {
        return this.fail('Trim to one complete phrase of up to 10 seconds.')
      }
      video.onended = () => this.finish()
      try {
        await video.play()
        if (generation === this.generation) this.collect()
      } catch {
        if (generation === this.generation) this.fail('Unable to play the selected video.')
      }
    }
    this.deadline = setTimeout(() => this.fail('Video timed out. Keep the tab visible.'), 18000)
    video.src = this.url = URL.createObjectURL(file)
  }

  collect() {
    const {width, height, limit} = this.config
    const v = this.video
    if (v.readyState >= 2 && v.currentTime - this.last >= 1/15 && this.frames.length < limit) {
      const scale = Math.min(width/v.videoWidth, height/v.videoHeight)
      const w = v.videoWidth*scale, h = v.videoHeight*scale
      this.ctx.fillRect(0, 0, width, height)
      this.ctx.drawImage(v, (width-w)/2, (height-h)/2, w, h)
      this.frames.push(this.ctx.getImageData(0, 0, width, height).data)
      this.last = v.currentTime
    }
    this.handle = requestAnimationFrame(() => this.collect())
  }

  async finish() {
    this.stop()
    if (this.frames.length < 3) return this.fail('Too few frames. Try a longer turn.')
    const payload = new Blob(this.frames, {type:'application/octet-stream'})
    this.frames = []
    const generation = this.generation
    await this.recognize(payload)
    if (generation === this.generation) document.getElementById('cancel').hidden = true
  }
}
