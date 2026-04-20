const tokenKey = "learning_mvp_token";

function token() {
  return localStorage.getItem(tokenKey) || "";
}

function headers() {
  const t = token();
  return t ? { Authorization: `Bearer ${t}` } : {};
}

async function api(path, options = {}) {
  const res = await fetch(path, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
  return data;
}

function setText(id, text) {
  document.getElementById(id).textContent = typeof text === "string" ? text : JSON.stringify(text, null, 2);
}

document.getElementById("btn-register").onclick = async () => {
  try {
    const phone = document.getElementById("phone").value.trim();
    const password = document.getElementById("password").value.trim();
    const r = await api("/api/v1/auth/register", { method: "POST", body: JSON.stringify({ phone, password }) });
    localStorage.setItem(tokenKey, r.access_token);
    setText("auth-status", "注册成功，已登录。token已保存。");
  } catch (e) {
    setText("auth-status", e.message);
  }
};

document.getElementById("btn-login").onclick = async () => {
  try {
    const phone = document.getElementById("phone").value.trim();
    const password = document.getElementById("password").value.trim();
    const r = await api("/api/v1/auth/login", { method: "POST", body: JSON.stringify({ phone, password }) });
    localStorage.setItem(tokenKey, r.access_token);
    setText("auth-status", "登录成功。token已保存。");
  } catch (e) {
    setText("auth-status", e.message);
  }
};

document.getElementById("btn-create-student").onclick = async () => {
  try {
    const nickname = document.getElementById("nickname").value.trim();
    const r = await api("/api/v1/students", {
      method: "POST",
      headers: headers(),
      body: JSON.stringify({ nickname }),
    });
    document.getElementById("student-id").value = r.id;
    setText("student-status", `学生创建成功，ID=${r.id}`);
  } catch (e) {
    setText("student-status", e.message);
  }
};

document.getElementById("btn-start-assessment").onclick = async () => {
  try {
    const student_id = document.getElementById("student-id").value.trim();
    const r = await api(`/api/v1/assessment/start?student_id=${student_id}`, { method: "POST", headers: headers() });
    setText("plan-output", r);
  } catch (e) {
    setText("plan-output", e.message);
  }
};

document.getElementById("btn-submit-assessment").onclick = async () => {
  try {
    const student_id = Number(document.getElementById("student-id").value.trim());
    const subject = document.getElementById("subject").value;
    const correct_rate = Number(document.getElementById("correct-rate").value);
    const r = await api("/api/v1/assessment/submit", {
      method: "POST",
      headers: headers(),
      body: JSON.stringify({ student_id, subject, correct_rate }),
    });
    setText("plan-output", r);
  } catch (e) {
    setText("plan-output", e.message);
  }
};

document.getElementById("btn-get-plan").onclick = async () => {
  try {
    const student_id = document.getElementById("student-id").value.trim();
    const subject = document.getElementById("subject").value;
    const r = await api(`/api/v1/learning-plan/today?student_id=${student_id}&subject=${subject}`, {
      headers: headers(),
    });
    setText("plan-output", r);
  } catch (e) {
    setText("plan-output", e.message);
  }
};

document.getElementById("btn-submit-answer").onclick = async () => {
  try {
    const student_id = Number(document.getElementById("student-id").value.trim());
    const question_id = Number(document.getElementById("question-id").value.trim());
    const answer = document.getElementById("answer").value;
    const r = await api("/api/v1/practice/submit-answer", {
      method: "POST",
      body: JSON.stringify({ student_id, question_id, answer, time_spent: 30, used_hint: false }),
    });
    setText("report-output", r);
  } catch (e) {
    setText("report-output", e.message);
  }
};

document.getElementById("btn-review").onclick = async () => {
  try {
    const student_id = document.getElementById("student-id").value.trim();
    const r = await api(`/api/v1/review/today?student_id=${student_id}`);
    setText("report-output", r);
  } catch (e) {
    setText("report-output", e.message);
  }
};

document.getElementById("btn-report").onclick = async () => {
  try {
    const student_id = document.getElementById("student-id").value.trim();
    const r = await api(`/api/v1/parent/weekly-report?student_id=${student_id}`, { headers: headers() });
    setText("report-output", r);
  } catch (e) {
    setText("report-output", e.message);
  }
};
