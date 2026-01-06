// Example: show console matches via API, you can extend for notifications
async function testMatch(blood_group, city) {
  const res = await fetch("/api/match", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ blood_group, city })
  });
  const data = await res.json();
  console.log("Matching requests:", data);
}

