document.getElementById("predict-form").addEventListener("submit", async function(e) {
    e.preventDefault();

    const data = {
        pregnancies: parseFloat(document.getElementById("pregnancies").value),
        glucose: parseFloat(document.getElementById("glucose").value),
        bp: parseFloat(document.getElementById("bp").value),
        skinthickness: parseFloat(document.getElementById("skinthickness").value),
        insulin: parseFloat(document.getElementById("insulin").value),
        bmi: parseFloat(document.getElementById("bmi").value),
        dpf: parseFloat(document.getElementById("dpf").value),
        age: parseFloat(document.getElementById("age").value)
    };

    try {
        const res = await fetch("/predict", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(data)
        });

        const result = await res.json();

        document.getElementById("result").style.display = "block";
        document.getElementById("result-text").textContent = result.prediction;
    } catch (error) {
        console.error("Error:", error);
        alert("Something went wrong. Please try again.");
    }
});
