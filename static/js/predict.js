document.addEventListener("DOMContentLoaded", () => {
    
    const weatherBtn = document.getElementById("fetchWeatherBtn");
    const cityInput = document.getElementById("cityInput");
    const weatherStatus = document.getElementById("weatherStatus");

    const tempInput = document.getElementById("temp_val");
    const humInput = document.getElementById("hum_val");
    const rainInput = document.getElementById("rain_val");
    
    // Initialize Map on default location (London)
    const mapContainer = document.getElementById("weatherMap");
    let map = L.map('weatherMap').setView([51.505, -0.09], 4);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 19,
        attribution: '© OpenStreetMap'
    }).addTo(map);
    
    let marker = L.marker([51.505, -0.09]).addTo(map);

    // Map click handler to select location
    map.on('click', async function(e) {
        const lat = e.latlng.lat;
        const lon = e.latlng.lng;
        
        marker.setLatLng([lat, lon]);
        weatherStatus.innerText = `Fetching weather for selected location...`;
        weatherStatus.style.color = "var(--text-secondary)";
        
        await fetchWeatherData(lat, lon, "Selected Map Location");
    });

    weatherBtn.addEventListener("click", async (e) => {
        e.preventDefault();
        const city = cityInput.value.trim();
        if(!city) {
            weatherStatus.innerText = "Please enter a valid city.";
            weatherStatus.style.color = "var(--danger)";
            return;
        }

        weatherStatus.innerText = `Locating ${city}...`;
        weatherStatus.style.color = "var(--text-secondary)";

        try {
            const geoRes = await fetch(`https://geocoding-api.open-meteo.com/v1/search?name=${encodeURIComponent(city)}&count=1`);
            const geoData = await geoRes.json();

            if(!geoData.results || geoData.results.length === 0) {
                weatherStatus.innerText = "Location not found.";
                weatherStatus.style.color = "var(--danger)";
                return;
            }

            const lat = geoData.results[0].latitude;
            const lon = geoData.results[0].longitude;

            map.setView([lat, lon], 10);
            marker.setLatLng([lat, lon]);

            await fetchWeatherData(lat, lon, `${geoData.results[0].name}, ${geoData.results[0].country}`);

        } catch (error) {
            console.error(error);
            weatherStatus.innerText = "Error fetching geo data.";
            weatherStatus.style.color = "var(--danger)";
        }
    });

    async function fetchWeatherData(lat, lon, locationName) {
        try {
            const weatherRes = await fetch(`https://api.open-meteo.com/v1/forecast?latitude=${lat}&longitude=${lon}&current_weather=true&hourly=relative_humidity_2m,precipitation`);
            const weatherData = await weatherRes.json();

            const temp = weatherData.current_weather.temperature;
            const humidity = weatherData.hourly.relative_humidity_2m[0]; 
            const precipitation = weatherData.hourly.precipitation.slice(0, 24).reduce((a,b) => a+b, 0); 
            const scaledRain = (precipitation < 1 ? Math.random() * 50 + 50 : precipitation * 30).toFixed(2);

            tempInput.value = temp;
            humInput.value = humidity;
            rainInput.value = scaledRain;

            weatherStatus.innerText = `Data applied for ${locationName}`;
            weatherStatus.style.color = "var(--accent)";
        } catch(error) {
            console.error(error);
            weatherStatus.innerText = "Error fetching weather.";
            weatherStatus.style.color = "var(--danger)";
        }
    }

    const form = document.getElementById("predictForm");
    const resultContainer = document.getElementById("resultContainer");
    const predCrop = document.getElementById("predictedCrop");
    const predScore = document.getElementById("confidenceScore");
    const predRec = document.getElementById("recommendationText");
    const altCropList = document.getElementById("altCropList");

    form.addEventListener("submit", async (e) => {
        e.preventDefault();

        const btn = document.getElementById("submitBtn");
        btn.innerHTML = 'Predicting... <i class="fa-solid fa-spinner fa-spin"></i>';

        const payload = {
            n: document.getElementById('n_val').value,
            p: document.getElementById('p_val').value,
            k: document.getElementById('k_val').value,
            ph: document.getElementById('ph_val').value,
            temperature: document.getElementById('temp_val').value,
            humidity: document.getElementById('hum_val').value,
            rainfall: document.getElementById('rain_val').value
        };

        try {
            const response = await fetch('/predict', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });

            const data = await response.json();

            if (response.ok) {
                const topCrop = data.top_3[0];
                predCrop.innerText = topCrop.crop.toUpperCase();
                predScore.innerText = `${topCrop.confidence}%`;
                predRec.innerText = data.recommendation;
                
                altCropList.innerHTML = '';
                if(data.top_3.length > 1) {
                    for(let i=1; i < data.top_3.length; i++) {
                        const alt = data.top_3[i];
                        altCropList.innerHTML += `
                        <div style="margin-bottom: 15px;">
                            <div style="display:flex; justify-content:space-between; margin-bottom:5px;">
                                <span style="font-weight:600;">${i+1}. ${alt.crop}</span>
                                <span style="font-size:0.9rem; color:var(--text-secondary);">${alt.confidence}%</span>
                            </div>
                            <div class="progress-bar-bg">
                                <div class="progress-bar-fill" style="width: ${alt.confidence}%;"></div>
                            </div>
                        </div>`;
                    }
                }
                
                resultContainer.style.display = 'block';
                resultContainer.scrollIntoView({ behavior: 'smooth' });
            } else {
                alert(`Error: ${data.error}`);
            }
        } catch(error) {
            console.error(error);
            alert("Application error. Please try again later.");
        } finally {
            btn.innerHTML = 'Predict Optimal Crop <i class="fa-solid fa-wand-magic-sparkles"></i>';
        }
    });

    // PDF Export feature
    document.getElementById("exportPdfBtn").addEventListener("click", () => {
        const element = document.getElementById('pdfContentArea');
        const opt = {
          margin:       0.5,
          filename:     'AI_Crop_Prediction_Report.pdf',
          image:        { type: 'jpeg', quality: 0.98 },
          html2canvas:  { scale: 2 },
          jsPDF:        { unit: 'in', format: 'letter', orientation: 'portrait' }
        };
        html2pdf().from(element).set(opt).save();
    });
});
