"use strict";

const tg = window.Telegram?.WebApp;
const local = ["localhost", "127.0.0.1"].includes(location.hostname);
if (!tg?.initData && !local) location.replace("https://t.me/NovaMusicTGBot");
tg?.ready();
tg?.expand();

const $ = (id) => document.getElementById(id);
const input = $("query");
const list = $("results");
const seek = $("seek");
const audio = new Audio();

let tracks = [];
let queue = [];
let index = -1;
let mode = "preview";
let yt = null;
let videoId = null;
let resumeAt = 0;
let retries = 0;
let ytReady = null;
let timer;
let request;

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text) node.textContent = text;
  return node;
}

const clock = (seconds) => {
  const value = Math.floor(seconds || 0);
  return `${Math.floor(value / 60)}:${String(value % 60).padStart(2, "0")}`;
};


function loadYouTube() {
  ytReady ??= new Promise((resolve, reject) => {
    window.onYouTubeIframeAPIReady = () => {
      const player = new YT.Player("yt", {
        playerVars: { playsinline: 1, controls: 0, rel: 0 },
        events: {
          onReady: () => resolve(player),
          onStateChange: (event) => {
            if (mode !== "full") return;
            if (event.data === YT.PlayerState.ENDED) return step(1);
            if (event.data === YT.PlayerState.PLAYING) applySound();
            setPlaying(event.data === YT.PlayerState.PLAYING);
          },
          onError: (event) => {
            if (mode !== "full") return;
            if (event.data === 5 && retries < 2) {
              retries += 1;
              player.loadVideoById({ videoId, startSeconds: resumeAt });
            } else playPreview(queue[index]);
          },
        },
      });
    };
    const script = document.createElement("script");
    script.src = "https://www.youtube.com/iframe_api";
    script.onerror = () => {
      ytReady = null;
      reject(new Error("YouTube is unavailable"));
    };
    document.head.append(script);
  });
  return ytReady;
}

function setPlaying(playing) {
  document.body.classList.toggle("playing", playing);
  $("toggle").textContent = playing ? "❚❚" : "▶";
}

function progress(current, duration) {
  const share = duration ? current / duration : 0;
  seek.value = Math.round(share * 1000);
  seek.style.setProperty("--done", `${share * 100}%`);
  $("elapsed").textContent = clock(current);
  $("total").textContent = clock(duration);
}

function markCurrent() {
  const id = queue[index]?.id;
  [...list.children].forEach((card, i) => card.classList.toggle("current", tracks[i].id === id));
}

function playPreview(track) {
  mode = "preview";
  yt?.stopVideo?.();
  $("mode").textContent = track.preview_url ? "Отрывок 30 секунд" : "Нет записи для прослушивания";
  if (!track.preview_url) return setPlaying(false);
  audio.src = track.preview_url;
  audio.play().catch(() => setPlaying(false));
}

async function play(position) {
  index = position;
  const track = queue[index];
  audio.pause();
  audio.removeAttribute("src");
  yt?.stopVideo?.();
  mode = "loading";
  setPlaying(false);
  progress(0, 0);

  $("player").hidden = false;
  $("art").src = track.cover_url;
  $("title").textContent = track.title;
  $("artist").textContent = track.artist;
  $("link").href = track.link;
  $("mode").textContent = "Загружаю…";
  markCurrent();

  try {
    const query = encodeURIComponent(`${track.artist} - ${track.title}`.slice(0, 200));
    const response = await fetch(`/api/video?q=${query}`);
    const found = response.ok ? (await response.json()).video_id : null;
    if (queue[index] !== track) return;
    if (!found) return playPreview(track);
    yt = await loadYouTube();
    if (queue[index] !== track) return;
    mode = "full";
    videoId = found;
    resumeAt = 0;
    retries = 0;
    $("mode").textContent = "Полная версия · YouTube";
    applySound();
    yt.loadVideoById(found);
  } catch {
    if (queue[index] === track) playPreview(track);
  }
}

function step(delta) {
  if (queue.length) play((index + delta + queue.length) % queue.length);
}

function toggle() {
  if (mode === "full") {
    const state = yt.getPlayerState();
    if (state === YT.PlayerState.PLAYING || state === YT.PlayerState.BUFFERING) yt.pauseVideo();
    else yt.playVideo();
  } else if (mode === "preview" && audio.src) {
    if (audio.paused) audio.play().catch(() => setPlaying(false));
    else audio.pause();
  }
}


const volume = $("volume");
let muted = false;

function applySound() {
  const level = Number(volume.value);
  const silent = muted || level === 0;
  audio.volume = level / 100;
  audio.muted = silent;
  if (yt?.setVolume) {
    yt.setVolume(level);
    if (silent) yt.mute();
    else yt.unMute();
  }
  volume.style.setProperty("--done", `${level}%`);
  $("mute").textContent = silent ? "🔇" : "🔊";
}

volume.addEventListener("input", () => {
  muted = false;
  applySound();
  try {
    localStorage.setItem("volume", volume.value);
  } catch {
  }
});
$("mute").addEventListener("click", () => {
  muted = !muted;
  applySound();
});
try {
  volume.value = localStorage.getItem("volume") ?? 100;
} catch {
}
applySound();

audio.addEventListener("play", () => setPlaying(true));
audio.addEventListener("pause", () => setPlaying(false));
audio.addEventListener("ended", () => step(1));
audio.addEventListener("timeupdate", () => {
  if (mode === "preview") progress(audio.currentTime, audio.duration);
});
setInterval(() => {
  if (mode === "full" && !seek.matches(":active")) progress(yt.getCurrentTime(), yt.getDuration());
}, 500);

function seekTo(commit) {
  const share = seek.value / 1000;
  const duration = mode === "full" ? yt.getDuration() : audio.duration;
  if (!duration) return;
  progress(share * duration, duration);
  if (mode !== "full") audio.currentTime = share * duration;
  else if (commit) {
    resumeAt = share * duration;
    retries = 0;
    yt.seekTo(resumeAt, true);
  }
}
seek.addEventListener("input", () => seekTo(false));
seek.addEventListener("change", () => seekTo(true));
$("toggle").addEventListener("click", toggle);
$("prev").addEventListener("click", () => step(-1));
$("next").addEventListener("click", () => step(1));
$("link").addEventListener("click", (event) => {
  if (!tg?.initData) return;
  event.preventDefault();
  tg.openLink($("link").href);
});


function card(track, position) {
  const item = element("li");
  item.tabIndex = 0;
  const cover = element("img");
  cover.src = track.cover_url;
  cover.alt = "";
  const info = element("div", "info");
  info.append(element("div", "title", track.title), element("div", "artist", track.artist));
  const bars = element("div", "bars");
  bars.append(element("i"), element("i"), element("i"));
  item.append(cover, info, bars, element("span", "artist", clock(track.duration)));

  const choose = () => {
    tg?.HapticFeedback?.impactOccurred("light");
    if (queue[index]?.id === track.id) return toggle();
    queue = tracks;
    play(position);
  };
  item.addEventListener("click", choose);
  item.addEventListener("keydown", (event) => event.key === "Enter" && choose());
  return item;
}

function show(found, message = "") {
  tracks = found;
  list.replaceChildren(...tracks.map(card));
  $("status").textContent = message;
  markCurrent();
}

async function search(query) {
  request?.abort();
  $("welcome").hidden = Boolean(query);
  if (!query) return show([]);
  request = new AbortController();
  $("status").textContent = "Ищу…";
  try {
    const response = await fetch(`/api/search?q=${encodeURIComponent(query)}`, {
      signal: request.signal,
    });
    if (!response.ok) throw new Error(response.status);
    const found = await response.json();
    show(found, found.length ? "" : "Ничего не нашлось 🤷");
  } catch (error) {
    if (error.name !== "AbortError") show([], "Не получилось найти, попробуй ещё раз");
  }
}

input.addEventListener("input", () => {
  clearTimeout(timer);
  timer = setTimeout(() => search(input.value.trim()), 350);
});

function searchNow(query) {
  input.value = query;
  search(query.trim());
}

$("chips").addEventListener("click", (event) => {
  if (event.target.tagName === "BUTTON") searchNow(event.target.textContent);
});

const initial = new URLSearchParams(location.search).get("q");
if (initial) searchNow(initial);
