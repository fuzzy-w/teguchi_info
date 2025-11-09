// メインアプリケーションロジック

// グローバル変数
let foreignInvestorChart = null;
let arbitrageChart = null;

// ページ読み込み時の初期化
document.addEventListener('DOMContentLoaded', function() {
    loadSignal();
    loadInvestorData();
    loadArbitrageData();

    // 5分ごとに更新
    setInterval(loadSignal, 5 * 60 * 1000);
});

// シグナルを読み込み
async function loadSignal() {
    try {
        const response = await fetch('/api/signal');
        const signal = await response.json();

        updateSignalCard(signal);
        updateMetrics(signal);
    } catch (error) {
        console.error('シグナル取得エラー:', error);
        document.getElementById('signal-content').innerHTML =
            '<p class="text-danger">データの取得に失敗しました</p>';
    }
}

// シグナルカードを更新
function updateSignalCard(signal) {
    const card = document.getElementById('signal-card');
    const content = document.getElementById('signal-content');

    // シグナルタイプに応じてカードのスタイルを変更
    card.className = 'card signal-card';
    if (signal.signal_type === 'buy') {
        card.classList.add('signal-buy');
    } else if (signal.signal_type === 'sell') {
        card.classList.add('signal-sell');
    } else {
        card.classList.add('signal-neutral');
    }

    // コンテンツを更新
    let signalTypeName = '';
    if (signal.signal_type === 'buy') {
        signalTypeName = '買いシグナル';
    } else if (signal.signal_type === 'sell') {
        signalTypeName = '売りシグナル';
    } else {
        signalTypeName = '中立';
    }

    content.innerHTML = `
        <div class="row">
            <div class="col-md-3">
                <h2 class="mb-0">${signalTypeName}</h2>
                <small class="text-muted">強度: ${signal.signal_strength.toFixed(0)}%</small>
            </div>
            <div class="col-md-3">
                <p class="mb-0"><strong>判定:</strong> ${signal.judgment}</p>
                <p class="mb-0"><small>スコア: ${signal.composite_score.toFixed(2)}</small></p>
            </div>
            <div class="col-md-6">
                <p class="mb-0">${signal.message}</p>
            </div>
        </div>
    `;
}

// メトリクスを更新
function updateMetrics(signal) {
    if (signal.details && signal.details.foreign_trend) {
        const foreign = signal.details.foreign_trend;
        document.getElementById('foreign-net-position').textContent =
            `${foreign.latest_net_position.toFixed(0)} 億円`;
        document.getElementById('foreign-trend').textContent =
            `トレンド: ${foreign.trend} (${foreign.consecutive_weeks}週連続)`;
    }

    if (signal.details && signal.details.arbitrage_pressure) {
        const arbitrage = signal.details.arbitrage_pressure;
        document.getElementById('arbitrage-buy-balance').textContent =
            `${arbitrage.arbitrage_buy_balance.toFixed(2)} 兆円`;
        document.getElementById('arbitrage-pressure').textContent =
            `圧力レベル: ${arbitrage.buy_pressure_level}`;
    }
}

// 投資部門別データを読み込み
async function loadInvestorData() {
    try {
        const response = await fetch('/api/investor-data?days=90');
        const result = await response.json();

        if (result.data && result.data.length > 0) {
            renderForeignInvestorChart(result.data);
        }
    } catch (error) {
        console.error('投資部門別データ取得エラー:', error);
    }
}

// 海外投資家チャートを描画
function renderForeignInvestorChart(data) {
    const ctx = document.getElementById('foreignInvestorChart').getContext('2d');

    const labels = data.map(d => d.date);
    const values = data.map(d => d.foreign_net_value / 100); // 億円単位

    if (foreignInvestorChart) {
        foreignInvestorChart.destroy();
    }

    foreignInvestorChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: '海外投資家ネット売買 (億円)',
                data: values,
                borderColor: 'rgb(75, 192, 192)',
                backgroundColor: 'rgba(75, 192, 192, 0.1)',
                tension: 0.1,
                fill: true
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: true,
                    position: 'top'
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: '億円'
                    }
                },
                x: {
                    title: {
                        display: true,
                        text: '日付'
                    }
                }
            }
        }
    });
}

// 裁定残高データを読み込み
async function loadArbitrageData() {
    try {
        const response = await fetch('/api/arbitrage-data?days=90');
        const result = await response.json();

        if (result.data && result.data.length > 0) {
            renderArbitrageChart(result.data);
        }
    } catch (error) {
        console.error('裁定データ取得エラー:', error);
    }
}

// 裁定残高チャートを描画
function renderArbitrageChart(data) {
    const ctx = document.getElementById('arbitrageChart').getContext('2d');

    const labels = data.map(d => d.date);
    const buyValues = data.map(d => d.arbitrage_buy_trillion);
    const sellValues = data.map(d => d.arbitrage_sell_trillion);

    if (arbitrageChart) {
        arbitrageChart.destroy();
    }

    arbitrageChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [
                {
                    label: '裁定買い残 (兆円)',
                    data: buyValues,
                    borderColor: 'rgb(255, 99, 132)',
                    backgroundColor: 'rgba(255, 99, 132, 0.1)',
                    tension: 0.1,
                    fill: false
                },
                {
                    label: '裁定売り残 (兆円)',
                    data: sellValues,
                    borderColor: 'rgb(54, 162, 235)',
                    backgroundColor: 'rgba(54, 162, 235, 0.1)',
                    tension: 0.1,
                    fill: false
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: true,
                    position: 'top'
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: '兆円'
                    }
                },
                x: {
                    title: {
                        display: true,
                        text: '日付'
                    }
                }
            }
        }
    });
}
