'use strict'
const el = id => document.getElementById(id)
const video = el('video')
const sample = el('sample')
const edit = el('correction')
let config, capture, revision = 0
let drafts = null
const language = el('language')
function chooseLanguage() {
  edit.lang = language.value
  if (!drafts) return
  edit.value = drafts[edit.lang]
  el('confirm').disabled = !edit.value.trim()
}
language.onchange = chooseLanguage

async function request(path, options) {
  const response = await fetch(path, options)
  const data = await response.json()
  if (!response.ok) throw Error(data.error || 'Could not load this turn.')
  return data
}

function error(message) {
  el('error').textContent = message
  el('error').scrollIntoView({block:'nearest'})
}

function reset(message) {
  revision++
  drafts = null
  edit.value = ''
  edit.disabled = el('confirm').disabled = el('discard').disabled = true
  el('candidate').textContent = message
  el('source').textContent = 'MODEL CANDIDATE'
  el('error').textContent = el('quality').textContent = el('truth').textContent = ''
  el('evidence').hidden = true
  el('evidence').open = false
  return revision
}

function review(result) {
  el('source').textContent = result.source.toUpperCase()
  if (result.frames) el('quality').textContent =
    result.tracked_frames + ' of ' + result.frames + ' frames tracked'
  if (result.action === 'retake') {
    el('candidate').textContent = 'Try again with your shoulders and hands visible.'
    return
  }
  const phrase = config.phrases[result.candidate]
  if (!phrase) return error('Unknown phrase. Please repeat the turn.')
  el('candidate').textContent = phrase
  drafts = {en:phrase, ...config.drafts[result.candidate]}
  chooseLanguage()
  if (result.expected) {
    el('truth').textContent = 'Source label · ' + config.phrases[result.expected]
    el('evidence').hidden = false
  }
  edit.disabled = el('confirm').disabled = el('discard').disabled = false
}

async function load() {
  capture?.clear()
  const current = reset('Loading sample…')
  const key = sample.value
  video.src = '/video/' + key
  el('position').textContent = (sample.selectedIndex+1) + ' / ' + sample.length
  try {
    const result = await request('/sample/' + key)
    if (current === revision) review(result)
  } catch (err) {
    if (current === revision) { reset('Sample unavailable'); error(err.message) }
  }
}

function step(offset) {
  sample.selectedIndex = (sample.selectedIndex + sample.length + offset) % sample.length
  load()
}
el('next').onclick = () => step(1)
el('prev').onclick = () => step(-1)
sample.onchange = load
edit.oninput = () => {
  if (drafts) drafts[edit.lang] = edit.value
  el('confirm').disabled = !edit.value.trim()
}
el('discard').onclick = () => reset('Discarded. Choose another turn.')
el('confirm').onclick = () => {
  if (edit.disabled || !edit.value.trim()) return
  stopVoice()
  el('caption').lang = edit.lang
  el('caption').textContent = edit.value
  el('speak').disabled = false
  reset('Confirmed. Ready for your next turn.')
  el('caption').scrollIntoView({block:'nearest'})
}

async function start() {
  config = await request('/config')
  if (config.live) {
    el('tools').hidden = false
    el('modeHelp').hidden = true
    capture = new Capture(video, config, async payload => {
      const current = reset('Recognizing this turn…')
      try {
        const result = await request('/recognize', {method:'POST', body:payload})
        if (current === revision) review(result)
      } catch (err) {
        if (current === revision) { reset('Turn unavailable'); error(err.message) }
      }
    }, reset, error)
  }
  el('mode').textContent = config.live ? 'Local model' : 'Recorded results'
  for (const text of Object.values(config.phrases)) {
    const item = document.createElement('li')
    item.textContent = text
    el('phrases').append(item)
  }
  for (const key of config.samples) sample.add(new Option('Clip ' + key, key))
  sample.value = '19'
  await load()
}
start().catch(err => error(err.message))

let speech = null
function stopVoice() {
  speech = null
  window.speechSynthesis?.cancel()
  el('stop').disabled = true
  el('voice').textContent = ''
}
el('stop').onclick = stopVoice
window.addEventListener('pagehide', stopVoice)
el('speak').onclick = () => {
  const caption = el('caption')
  stopVoice()
  const voice = window.speechSynthesis?.getVoices().find(v =>
    v.localService && v.lang.toLowerCase().split(/[-_]/)[0] === caption.lang)
  if (!voice) {
    el('voice').textContent = 'No local voice available for this language. Use the caption.'
    return
  }
  const line = speech = new SpeechSynthesisUtterance(caption.textContent)
  line.voice = voice
  line.lang = voice.lang
  line.onend = line.onerror = event => {
    if (speech !== line) return
    speech = null
    el('stop').disabled = true
    el('voice').textContent = event.type === 'error' ? 'Speech unavailable. Use the caption.' : ''
  }
  el('stop').disabled = false
  window.speechSynthesis.speak(line)
}
