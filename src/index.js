@import url('https://fonts.googleapis.com/css2?family=Vazirmatn:wght@400;500;600;700;800&display=swap');

:root {
  --bg: #090817;
  --panel: rgba(25, 23, 53, .78);
  --purple: #a66cff;
  --cyan: #45e7f2;
  --text: #f7f4ff;
  --muted: #aaa5c5;
}

* {
  box-sizing: border-box;
}

html {
  overflow-x: hidden;
  scroll-behavior: smooth;
}

body {
  margin: 0;
  min-height: 100vh;
  background:
    radial-gradient(ellipse at 50% 20%, #282052 0%, transparent 42%),
    radial-gradient(ellipse at 5% 65%, #17274b 0%, transparent 35%),
    var(--bg);
  color: var(--text);
  font-family: 'Vazirmatn', sans-serif;
  overflow-x: hidden;
}

button, input, select {
  font: inherit;
}

button {
  cursor: pointer;
}

.topbar {
  width: min(1200px, calc(100% - 32px));
  min-height: 76px;
  margin: 16px auto 0;
  padding: 12px 20px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  border: 1px solid rgba(177, 139, 255, .2);
  background: rgba(15, 13, 36, .8);
  backdrop-filter: blur(18px);
  border-radius: 20px;
}

.logo {
  display: flex;
  align-items: center;
  gap: 10px;
  color: white;
  text-decoration: none;
  font-size: 21px;
  font-weight: 800;
  letter-spacing: 1px;
  white-space: nowrap;
}

.logo b {
  color: var(--cyan);
}

.logo-symbol {
  width: 40px;
  height: 40px;
  display: grid;
  place-items: center;
  border-radius: 13px;
  background: linear-gradient(135deg, #a45bff, #28dce9);
  color: #090817;
  font-size: 25px;
  box-shadow: 0 0 24px #a45bff66;
}

.top-actions {
  display: flex;
  align-items: center;
  gap: 9px;
}

.top-actions button,
.top-actions select {
  min-height: 38px;
  padding: 7px 13px;
  border-radius: 11px;
  border: 1px solid #ffffff20;
  color: white;
  background: #ffffff0b;
  font-size: 12px;
}

.top-actions select {
  max-width: 105px;
}

.premium-button {
  background: linear-gradient(110deg, #8248d8, #b45aff) !important;
  border: 0 !important;
}

.main-content {
  width: min(1120px, calc(100% - 32px));
  margin: auto;
}

.welcome {
  text-align: center;
  padding: 38px 12px 12px;
}

.eyebrow {
  color: var(--cyan);
  font-size: 12px;
  letter-spacing: .5px;
}

.welcome h1 {
  margin: 10px 0;
  font-size: clamp(24px, 4vw, 39px);
}

.welcome h1 span {
  color: var(--purple);
  text-shadow: 0 0 25px #a66cff80;
}

.welcome p {
  margin: 0;
  color: var(--muted);
  font-size: 13px;
}

.assistant-area {
  position: relative;
  display: flex;
  align-items: center;
  flex-direction: column;
  padding: 22px 12px 24px;
  overflow: hidden;
}

.assistant-glow {
  position: absolute;
  width: 270px;
  height: 270px;
  top: 10px;
  border-radius: 50%;
  background: #8c4cff25;
  filter: blur(65px);
  pointer-events: none;
}

.assistant-avatar {
  position: relative;
  width: clamp(125px, 19vw, 175px);
  aspect-ratio: 1;
  display: grid;
  place-items: center;
  border-radius: 50%;
  background: linear-gradient(145deg, #a76bff, #42dce9);
  box-shadow: 0 0 25px #9a5cff55, 0 0 65px #41dce922;
  z-index: 1;
}

.avatar-face {
  width: 91%;
  height: 91%;
  border-radius: 50%;
  display: grid;
  place-items: center;
  background:
    radial-gradient(circle at 35% 30%, #51457c, #15152c 70%);
  border: 3px solid #ffffff80;
  font-size: 30px;
  font-weight: 800;
  color: var(--cyan);
}

.avatar-orbit {
  position: absolute;
  inset: -10px;
  border: 1px solid #a66cff99;
  border-radius: 50%;
  animation: orbit 12s linear infinite;
}

.online-dot {
  position: absolute;
  width: 17px;
  height: 17px;
  bottom: 10px;
  right: 12px;
  background: #47f6ac;
  border: 3px solid #16132c;
  border-radius: 50%;
}

@keyframes orbit {
  to { transform: rotate(360deg); }
}

.assistant-info {
  text-align: center;
  margin-top: 15px;
}

.assistant-info h2 {
  margin: 0;
  font-size: 17px;
}

.assistant-info p {
  color: var(--muted);
  font-size: 12px;
  margin: 5px 0;
}

.character-list {
  display: flex;
  justify-content: center;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 16px;
}

.character {
  width: 86px;
  padding: 10px 5px;
  color: white;
  border: 1px solid #ffffff20;
  border-radius: 15px;
  background: #ffffff09;
}

.character span {
  display: block;
  font-size: 24px;
}

.character small {
  display: block;
  margin-top: 5px;
  font-size: 10px;
  color: var(--muted);
}

.character.active {
  border-color: var(--cyan);
  background: #45e7f21a;
}

.create-avatar {
  margin-top: 15px;
  padding: 11px 23px;
  border: 1px solid #b18aff80;
  border-radius: 13px;
  color: white;
  background: linear-gradient(110deg, #6936b8, #315caa);
  box-shadow: 0 0 25px #8955ff30;
}

.tools-section {
  margin-top: 16px;
}

.section-heading {
  display: flex;
  align-items: end;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 15px;
}

.section-heading h2 {
  font-size: 20px;
  margin: 4px 0 0;
}

.tool-count {
  color: var(--muted);
  font-size: 11px;
}

.tools-grid {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 12px;
}

.tool-card {
  min-width: 0;
  min-height: 125px;
  padding: 15px 7px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-direction: column;
  text-align: center;
  color: white;
  border: 1px solid #ffffff17;
  border-radius: 17px;
  background: linear-gradient(145deg, #252044aa, #131329cc);
  transition: .25s ease;
}

.tool-card:hover {
  transform: translateY(-4px);
  border-color: var(--cyan);
  box-shadow: 0 8px 30px #45e7f21b;
}

.tool-icon {
  font-size: 29px;
  margin-bottom: 8px;
}

.tool-card strong {
  font-size: 12px;
}

.tool-card small {
  color: var(--muted);
  font-size: 10px;
  margin-top: 5px;
}

.free-plan {
  margin-top: 22px;
  padding: 20px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 15px;
  border: 1px solid #9d73ff55;
  border-radius: 19px;
  background: linear-gradient(110deg, #39245e99, #142d4b99);
}

.free-label {
  color: var(--cyan);
  font-size: 11px;
}

.free-plan h2 {
  font-size: 18px;
  margin: 5px 0;
}

.free-plan p {
  margin: 0;
  color: var(--muted);
  font-size: 11px;
}

.daily-counter {
  min-width: 95px;
  min-height: 85px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-direction: column;
  border: 1px solid #ffffff25;
  border-radius: 15px;
  background: #ffffff0c;
}

.daily-counter strong {
  color: var(--cyan);
  font-size: 30px;
}

.daily-counter span {
  font-size: 10px;
}

.chat-box {
  margin: 22px 0 35px;
  padding: 17px;
  border: 1px solid #ffffff20;
  border-radius: 18px;
  background: #17152e;
}

.chat-title {
  margin-bottom: 12px;
  font-size: 13px;
}

.chat-status {
  display: inline-block;
  width: 8px;
  height: 8px;
  margin-left: 6px;
  border-radius: 50%;
  background: #45efae;
}

.chat-input-row {
  display: flex;
  gap: 9px;
}

.chat-input-row input {
  flex: 1;
  width: 0;
  min-width: 0;
  padding: 12px;
  color: white;
  background: #ffffff0b;
  border: 1px solid #ffffff20;
  border-radius: 11px;
  outline: none;
}

.chat-input-row button {
  padding: 0 15px;
  color: white;
  border: 0;
  border-radius: 11px;
  background: #633dc0;
}

#sendButton {
  background: linear-gradient(110deg, #8248d8, #397bba);
}

.prototype-note {
  margin: 9px 0 0;
  color: var(--muted);
  font-size: 10px;
}

footer {
  text-align: center;
  color: var(--muted);
  font-size: 11px;
}

.nature-scene {
  min-height: 125px;
  display: grid;
  place-items: center;
  background:
    linear-gradient(0deg, #090817, #09081733),
    url("https://images.unsplash.com/photo-1470770841072-f978cf4d019e?w=1400")
    center 55% / cover;
}

.nature-text {
  color: white;
  font-size: 16px;
  text-shadow: 0 2px 12px #000;
}

footer > p {
  padding: 10px;
}

/* تبلت */
@media (max-width: 800px) {
  .tools-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }

  .topbar {
    align-items: flex-start;
    flex-direction: column;
  }

  .top-actions {
    width: 100%;
    flex-wrap: wrap;
  }
}

/* موبایل */
@media (max-width: 480px) {
  .main-content {
    width: calc(100% - 22px);
  }

  .topbar {
    width: calc(100% - 22px);
    padding: 12px;
  }

  .top-actions button,
  .top-actions select {
    flex: 1;
    padding: 7px 5px;
    font-size: 10px;
  }

  .tools-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 9px;
  }

  .tool-card {
    min-height: 112px;
  }

  .free-plan {
    padding: 14px;
  }

  .free-plan h2 {
    font-size: 15px;
  }

  .free-plan p {
    line-height: 1.8;
  }

  .daily-counter {
    min-width: 76px;
  }

  .section-heading h2 {
    font-size: 17px;
  }

  .chat-input-row {
    flex-wrap: wrap;
  }

  .chat-input-row input {
    flex-basis: 100%;
    width: 100%;
  }

  .chat-input-row button {
    min-height: 40px;
  }
        }
