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
  display('Signer', edit.lang, edit.value)
  reset('Confirmed. Ready for your next turn.')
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

const turns = []
const message = el('message')
function display(speaker, lang, text) {
  stopVoice()
  const turn = {speaker, lang, text}
  turns.push(turn)
  const history = el('history')
  const row = document.createElement('li')
  const title = document.createElement('b')
  title.textContent = speaker
  const body = document.createElement('p')
  body.lang = lang
  body.dir = 'auto'
  body.textContent = text
  row.append(title, body)
  history.append(row)
  if (turns.length > 50) {
    turns.shift()
    history.firstElementChild.remove()
  }
  history.scrollTop = history.scrollHeight
  el('speaker').textContent = speaker.toUpperCase() + ' · CONFIRMED CAPTION'
  el('caption').lang = lang
  el('caption').dir = 'auto'
  el('caption').textContent = text
  el('speak').disabled = lang === 'und'
  el('save').disabled = el('clear').disabled = false
  el('caption').scrollIntoView({block:'nearest'})
}
message.oninput = () => {
  el('send').disabled = el('manual').disabled = !message.value.trim()
}
function manual(speaker) {
  if (!message.value.trim()) return
  display(speaker, el('replyLanguage').value, message.value)
  message.value = ''
  message.oninput()
}
el('reply').onsubmit = event => {
  event.preventDefault()
  manual('Partner')
}
el('manual').onclick = () => manual('Signer')
el('save').onclick = () => {
  const url = URL.createObjectURL(new Blob([JSON.stringify(turns, null, 2)], {type:'application/json'}))
  const link = document.createElement('a')
  link.href = url
  link.download = 'confirmed-turns.json'
  link.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
el('clear').onclick = () => {
  stopVoice()
  capture?.clear()
  reset('Choose a new turn.')
  turns.length = 0
  message.value = ''
  message.oninput()
  el('history').replaceChildren()
  el('caption').textContent = 'Your confirmed words will appear here.'
  el('caption').lang = 'en'
  el('speaker').textContent = 'CONFIRMED CAPTION'
  el('save').disabled = el('clear').disabled = el('speak').disabled = true
}
