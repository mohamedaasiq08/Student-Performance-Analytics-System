
document.addEventListener("DOMContentLoaded", function () {

    const data = window.analyticsData || {};

    // SUBJECT-WISE BAR CHART
    const subjectCanvas = document.getElementById("subjectChart");

    if (subjectCanvas) {
        new Chart(subjectCanvas, {
            type: "bar",
            data: {
                labels: data.subjects || [],
                datasets: [{
                    label: "Average Percentage",
                    data: data.subjectAverages || [],
                    backgroundColor: "#4776e6",
                    borderRadius: 6
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: true,
                scales: {
                    y: {
                        beginAtZero: true,
                        max: 100,
                        title: {
                            display: true,
                            text: "Percentage"
                        }
                    }
                }
            }
        });
    }

    // GRADE DISTRIBUTION DOUGHNUT CHART
    const gradeCanvas = document.getElementById("gradeChart");

    if (gradeCanvas) {
        new Chart(gradeCanvas, {
            type: "doughnut",
            data: {
                labels: data.grades || [],
                datasets: [{
                    label: "Students",
                    data: data.gradeCounts || [],
                    backgroundColor: [
                        "#4776e6",
                        "#38b2ac",
                        "#ed8936",
                        "#9f7aea",
                        "#48bb78",
                        "#e53e3e"
                    ]
                }]
            },
            options: {
                responsive: true
            }
        });
    }

    // STUDENT COMPARISON CHART
    const comparisonCanvas =
        document.getElementById("comparisonChart");

    if (comparisonCanvas) {
        new Chart(comparisonCanvas, {
            type: "bar",
            data: {
                labels: data.comparisonNames || [],
                datasets: [{
                    label: "Student Percentage",
                    data: data.comparisonScores || [],
                    backgroundColor: "#38a169",
                    borderRadius: 6
                }]
            },
            options: {
                responsive: true,
                scales: {
                    y: {
                        beginAtZero: true,
                        max: 100
                    }
                }
            }
        });
    }

});
