const API_BASE = "http://127.0.0.1:5000/api";
const FLAG_BASE = "https://flagcdn.com/w80";
const FLAG_FALLBACK = "https://placehold.co/80x60/0e2c44/e7f1f7?text=TEAM";

const FLAG_CODE_MAP = {
  "United States": "us",
  "Mexico": "mx",
  "Canada": "ca",
  "Argentina": "ar",
  "Brazil": "br",
  "France": "fr",
  "England": "gb",
  "Spain": "es",
  "Germany": "de",
  "Portugal": "pt",
  "Netherlands": "nl",
  "Belgium": "be",
  "Croatia": "hr",
  "Morocco": "ma",
  "Japan": "jp",
  "South Korea": "kr",
  "Iran": "ir",
  "Saudi Arabia": "sa",
  "Qatar": "qa",
  "Australia": "au",
  "Jordan": "jo",
  "Iraq": "iq",
  "Uzbekistan": "uz",
  "Egypt": "eg",
  "Algeria": "dz",
  "Tunisia": "tn",
  "Senegal": "sn",
  "Ghana": "gh",
  "South Africa": "za",
  "Ivory Coast": "ci",
  "Cape Verde": "cv",
  "DR Congo": "cd",
  "Uruguay": "uy",
  "Colombia": "co",
  "Ecuador": "ec",
  "Paraguay": "py",
  "New Zealand": "nz",
  "Haiti": "ht",
  "Curaçao": "cw",
  "Panama": "pa",
  "Austria": "at",
  "Bosnia and Herzegovina": "ba",
  "Czech Republic": "cz",
  "Norway": "no",
  "Scotland": "gb",
  "Sweden": "se",
  "Switzerland": "ch",
  "Turkey": "tr"
};

const GROUPS = [
  {
    name: "A",
    teams: ["Mexico", "South Africa", "South Korea", "Czech Republic"]
  },
  {
    name: "B",
    teams: ["Canada", "Qatar", "Switzerland", "Bosnia and Herzegovina"]
  },
  {
    name: "C",
    teams: ["Brazil", "Morocco", "Haiti", "Scotland"]
  },
  {
    name: "D",
    teams: ["United States", "Paraguay", "Australia", "Turkey"]
  },
  {
    name: "E",
    teams: ["Germany", "Ecuador", "Ivory Coast", "Curaçao"]
  },
  {
    name: "F",
    teams: ["Netherlands", "Japan", "Tunisia", "Sweden"]
  },
  {
    name: "G",
    teams: ["Belgium", "Iran", "Egypt", "New Zealand"]
  },
  {
    name: "H",
    teams: ["Spain", "Uruguay", "Saudi Arabia", "Cape Verde"]
  },
  {
    name: "I",
    teams: ["France", "Senegal", "Norway", "Iraq"]
  },
  {
    name: "J",
    teams: ["Argentina", "Algeria", "Austria", "Jordan"]
  },
  {
    name: "K",
    teams: ["Portugal", "Colombia", "Uzbekistan", "DR Congo"]
  },
  {
    name: "L",
    teams: ["England", "Croatia", "Ghana", "Panama"]
  }
];

const SAMPLE_MATCHES = [
  ["Argentina", "France"],
  ["Brazil", "Morocco"],
  ["Portugal", "Colombia"],
  ["England", "Croatia"],
  ["Spain", "Uruguay"],
  ["Germany", "Ecuador"],
  ["Jordan", "Austria"],
  ["United States", "Australia"]
];

let teamsData = [];

const introPage = document.getElementById("introPage");
const introVideo = document.getElementById("introVideo");
const skipBtn = document.getElementById("skipBtn");
const soundBtn = document.getElementById("soundBtn");
const enterBtn = document.getElementById("enterBtn");

const homeTeamSelect = document.getElementById("homeTeamSelect");
const awayTeamSelect = document.getElementById("awayTeamSelect");
const neutralCheck = document.getElementById("neutralCheck");
const predictBtn = document.getElementById("predictBtn");
const statusBox = document.getElementById("statusBox");

const groupsGrid = document.getElementById("groupsGrid");
const sampleMatches = document.getElementById("sampleMatches");
const resultCard = document.getElementById("resultCard");

const modalOverlay = document.getElementById("modalOverlay");
const modalClose = document.getElementById("modalClose");
const modalHomeFlag = document.getElementById("modalHomeFlag");
const modalAwayFlag = document.getElementById("modalAwayFlag");
const modalHomeName = document.getElementById("modalHomeName");
const modalAwayName = document.getElementById("modalAwayName");
const winnerBox = document.getElementById("winnerBox");
const probabilitiesBox = document.getElementById("probabilitiesBox");
const featureGrid = document.getElementById("featureGrid");

const daysBox = document.getElementById("daysBox");
const hoursBox = document.getElementById("hoursBox");
const minutesBox = document.getElementById("minutesBox");
const secondsBox = document.getElementById("secondsBox");

function getFlagUrl(teamName) {
  const code = FLAG_CODE_MAP[teamName];

  if (!code) {
    return FLAG_FALLBACK;
  }

  return `${FLAG_BASE}/${code}.png`;
}

function hideIntro() {
  introPage.classList.add("hidden");

  if (introVideo) {
    introVideo.pause();
  }
}

function setupIntro() {
  skipBtn.addEventListener("click", hideIntro);
  enterBtn.addEventListener("click", hideIntro);

  soundBtn.addEventListener("click", () => {
    introVideo.muted = !introVideo.muted;
    soundBtn.textContent = introVideo.muted ? "Sound" : "Muted";
  });

  introVideo.addEventListener("ended", () => {
    enterBtn.style.display = "block";
  });

  setTimeout(() => {
    enterBtn.style.display = "block";
  }, 2500);
}

function updateCountdown() {
  const targetDate = new Date("2026-06-11T00:00:00");
  const now = new Date();
  const diff = targetDate - now;

  if (diff <= 0) {
    daysBox.textContent = "00";
    hoursBox.textContent = "00";
    minutesBox.textContent = "00";
    secondsBox.textContent = "00";
    return;
  }

  const days = Math.floor(diff / 86400000);
  const hours = Math.floor((diff % 86400000) / 3600000);
  const minutes = Math.floor((diff % 3600000) / 60000);
  const seconds = Math.floor((diff % 60000) / 1000);

  daysBox.textContent = String(days).padStart(2, "0");
  hoursBox.textContent = String(hours).padStart(2, "0");
  minutesBox.textContent = String(minutes).padStart(2, "0");
  secondsBox.textContent = String(seconds).padStart(2, "0");
}

async function loadTeams() {
  try {
    const response = await fetch(`${API_BASE}/teams`);
    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.message || "Failed to load teams.");
    }

    teamsData = data.teams || [];

    fillTeamSelect(homeTeamSelect, "Choose home team");
    fillTeamSelect(awayTeamSelect, "Choose away team");

    renderGroups();
    renderSampleMatches();

    statusBox.textContent = `${teamsData.length} teams loaded successfully.`;
  } catch (error) {
    statusBox.textContent = `Error: ${error.message}`;
    homeTeamSelect.innerHTML = `<option value="">Failed to load teams</option>`;
    awayTeamSelect.innerHTML = `<option value="">Failed to load teams</option>`;
  }
}

function fillTeamSelect(selectElement, placeholder) {
  selectElement.innerHTML = "";

  const placeholderOption = document.createElement("option");
  placeholderOption.value = "";
  placeholderOption.textContent = placeholder;
  selectElement.appendChild(placeholderOption);

  teamsData.forEach((team) => {
    const option = document.createElement("option");
    option.value = team.team;
    option.textContent = `${team.team} | Rank ${team.rank}`;
    selectElement.appendChild(option);
  });
}

function findTeam(teamName) {
  return teamsData.find((item) => item.team === teamName);
}

function renderGroups() {
  groupsGrid.innerHTML = "";

  GROUPS.forEach((group) => {
    const card = document.createElement("div");
    card.className = "group-card";

    const rows = group.teams.map((teamName) => {
      const team = findTeam(teamName);
      const rank = team ? team.rank : "N/A";

      return `
        <div class="team-row">
          <img class="team-flag" src="${getFlagUrl(teamName)}" alt="${teamName}" onerror="this.src='${FLAG_FALLBACK}'" />
          <div class="team-name">${teamName}</div>
          <div class="team-rank">#${rank}</div>
        </div>
      `;
    }).join("");

    card.innerHTML = `
      <div class="group-header">
        <div class="group-name">Group ${group.name}</div>
        <div class="group-count">4 Teams</div>
      </div>
      ${rows}
    `;

    groupsGrid.appendChild(card);
  });
}

function renderSampleMatches() {
  sampleMatches.innerHTML = "";

  SAMPLE_MATCHES.forEach(([homeTeam, awayTeam]) => {
    const match = document.createElement("div");
    match.className = "sample-match";

    match.innerHTML = `
      <div class="sample-team">
        <img src="${getFlagUrl(homeTeam)}" alt="${homeTeam}" onerror="this.src='${FLAG_FALLBACK}'" />
        <span>${homeTeam}</span>
      </div>

      <div class="vs-text">VS</div>

      <div class="sample-team">
        <img src="${getFlagUrl(awayTeam)}" alt="${awayTeam}" onerror="this.src='${FLAG_FALLBACK}'" />
        <span>${awayTeam}</span>
      </div>
    `;

    match.addEventListener("click", () => {
      homeTeamSelect.value = homeTeam;
      awayTeamSelect.value = awayTeam;
      predictMatch();
    });

    sampleMatches.appendChild(match);
  });
}

async function predictMatch() {
  const homeTeam = homeTeamSelect.value;
  const awayTeam = awayTeamSelect.value;

  if (!homeTeam || !awayTeam) {
    statusBox.textContent = "Please choose two teams.";
    return;
  }

  if (homeTeam === awayTeam) {
    statusBox.textContent = "Please choose two different teams.";
    return;
  }

  predictBtn.disabled = true;
  statusBox.textContent = "Predicting match result...";

  try {
    const response = await fetch(`${API_BASE}/predict`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify({
        home_team: homeTeam,
        away_team: awayTeam,
        neutral: neutralCheck.checked,
        tournament: "FIFA World Cup",
        year: 2026,
        month: 6
      })
    });

    const data = await response.json();

    if (!response.ok || !data.success) {
      throw new Error(data.message || "Prediction failed.");
    }

    statusBox.textContent = "Prediction completed successfully.";

    renderResultCard(data);
    openResultModal(data);
  } catch (error) {
    statusBox.textContent = `Error: ${error.message}`;
  } finally {
    predictBtn.disabled = false;
  }
}

function renderResultCard(data) {
  const probabilitiesHtml = Object.entries(data.probabilities).map(([label, value]) => {
    return `
      <div class="prob-row">
        <div class="prob-top">
          <span>${label}</span>
          <strong>${value}%</strong>
        </div>
        <div class="prob-bar">
          <div class="prob-fill" style="width:${value}%"></div>
        </div>
      </div>
    `;
  }).join("");

  resultCard.classList.remove("empty");
  resultCard.innerHTML = `
    <p>${data.home_team} vs ${data.away_team}</p>
    <div class="prediction-winner">${data.winner}</div>
    <p>${data.prediction}</p>
    ${probabilitiesHtml}
  `;
}

function openResultModal(data) {
  modalHomeFlag.src = getFlagUrl(data.home_team);
  modalAwayFlag.src = getFlagUrl(data.away_team);
  modalHomeName.textContent = data.home_team;
  modalAwayName.textContent = data.away_team;

  winnerBox.textContent = `Prediction: ${data.winner}`;

  probabilitiesBox.innerHTML = Object.entries(data.probabilities).map(([label, value]) => {
    return `
      <div class="prob-row">
        <div class="prob-top">
          <span>${label}</span>
          <strong>${value}%</strong>
        </div>
        <div class="prob-bar">
          <div class="prob-fill" style="width:${value}%"></div>
        </div>
      </div>
    `;
  }).join("");

  featureGrid.innerHTML = `
    <div class="feature-item">
      <span>Home Rank</span>
      <strong>${data.features.home_rank}</strong>
    </div>

    <div class="feature-item">
      <span>Away Rank</span>
      <strong>${data.features.away_rank}</strong>
    </div>

    <div class="feature-item">
      <span>Home Points</span>
      <strong>${data.features.home_points}</strong>
    </div>

    <div class="feature-item">
      <span>Away Points</span>
      <strong>${data.features.away_points}</strong>
    </div>

    <div class="feature-item">
      <span>Rank Difference</span>
      <strong>${data.features.rank_diff}</strong>
    </div>

    <div class="feature-item">
      <span>Points Difference</span>
      <strong>${data.features.points_diff.toFixed(2)}</strong>
    </div>
  `;

  modalOverlay.classList.add("open");
}

function closeModal() {
  modalOverlay.classList.remove("open");
}

function setupEvents() {
  predictBtn.addEventListener("click", predictMatch);
  modalClose.addEventListener("click", closeModal);

  modalOverlay.addEventListener("click", (event) => {
    if (event.target === modalOverlay) {
      closeModal();
    }
  });
}

function init() {
  setupIntro();
  setupEvents();
  updateCountdown();
  setInterval(updateCountdown, 1000);
  loadTeams();
}

init();