/**
 * quiz.js – MCQ quiz engine
 */

let questions = [];
let current = 0;
let score = 0;
let answered = false;

function startQuiz() {
  document.getElementById('start-btn').disabled = true;
  document.getElementById('quiz-loader').style.display = 'flex';

  fetch('/api/quiz')
    .then(r => r.json())
    .then(data => {
      document.getElementById('quiz-loader').style.display = 'none';
      document.getElementById('start-btn').disabled = false;

      if (data.error) { alert(data.error); return; }

      questions = data.questions;
      current = 0;
      score = 0;
      answered = false;

      document.getElementById('quiz-start').style.display = 'none';
      document.getElementById('quiz-area').style.display = 'block';
      document.getElementById('quiz-result').style.display = 'none';
      renderQuestion();
    })
    .catch(() => {
      document.getElementById('quiz-loader').style.display = 'none';
      document.getElementById('start-btn').disabled = false;
      alert('Failed to load quiz. Is the server running?');
    });
}

function renderQuestion() {
  const q = questions[current];
  answered = false;

  document.getElementById('quiz-progress').textContent =
    `Question ${current + 1} / ${questions.length}`;
  document.getElementById('quiz-score-live').textContent = `Score: ${score}`;
  document.getElementById('question-text').textContent = q.question;

  const container = document.getElementById('options-container');
  container.innerHTML = '';
  q.options.forEach((option, idx) => {
    const btn = document.createElement('button');
    btn.className = 'option-btn';
    btn.textContent = `${String.fromCharCode(65 + idx)}. ${option}`;
    btn.onclick = () => selectAnswer(option, q.answer, btn);
    container.appendChild(btn);
  });

  const feedback = document.getElementById('feedback-box');
  feedback.style.display = 'none';
  feedback.textContent = '';
  document.getElementById('next-btn').style.display = 'none';
}

function selectAnswer(chosen, correct, selectedBtn) {
  if (answered) return;
  answered = true;

  const allBtns = document.querySelectorAll('.option-btn');
  allBtns.forEach(b => b.disabled = true);

  const isCorrect = chosen.toLowerCase() === correct.toLowerCase();
  if (isCorrect) {
    score++;
    selectedBtn.classList.add('correct');
  } else {
    selectedBtn.classList.add('wrong');
    // Highlight correct answer
    allBtns.forEach(b => {
      if (b.textContent.toLowerCase().includes(correct.toLowerCase()))
        b.classList.add('correct');
    });
  }

  const fb = document.getElementById('feedback-box');
  fb.style.display = 'block';
  fb.className = `feedback-box ${isCorrect ? 'correct' : 'wrong'}`;
  fb.textContent = isCorrect
    ? '✅ Correct! Well done.'
    : `❌ Incorrect. The correct answer is: "${correct}"`;

  document.getElementById('quiz-score-live').textContent = `Score: ${score}`;
  document.getElementById('next-btn').style.display = 'inline-flex';
}

function nextQuestion() {
  current++;
  if (current >= questions.length) {
    showResult();
  } else {
    renderQuestion();
  }
}

function showResult() {
  document.getElementById('quiz-area').style.display = 'none';
  document.getElementById('quiz-result').style.display = 'block';

  document.getElementById('final-score').textContent = score;
  document.getElementById('total-questions').textContent = questions.length;

  const pct = (score / questions.length) * 100;
  let label;
  if (pct === 100) label = '🏆 Perfect Score! Outstanding!';
  else if (pct >= 80) label = '🌟 Excellent! Great job!';
  else if (pct >= 60) label = '👍 Good work! Keep practising.';
  else if (pct >= 40) label = '📚 Needs more revision. Review your notes.';
  else label = '💪 Keep going! Upload more notes and try again.';

  document.getElementById('score-label').textContent = label;
}

function retakeQuiz() {
  document.getElementById('quiz-result').style.display = 'none';
  document.getElementById('quiz-start').style.display = 'block';
  questions = [];
}

