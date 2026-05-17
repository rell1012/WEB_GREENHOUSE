from flask import Flask, request, jsonify, render_template, Response, session, redirect, url_for
import mysql.connector
import csv
import io
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'kunci_rahasia_agrikultur'

def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="user_kelompok2",       
        password="rahasia123",       
        database="db_kelompok2"      
    )

@app.route('/')
def dashboard():
    # 👮‍♂️ SATPAM UTAMA: Mencegah orang asing langsung masuk ke dashboard
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    return render_template('index.html')

@app.route('/grafik')
def grafik():
    # Satpam grafik biar gak diintip sebelum login
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    return render_template('grafik.html')

@app.route('/historical-data')
def historical_page():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    return render_template('history.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        # Logika akses masuk untuk Admin
        if request.form['username'] == 'admin' and request.form['password'] == 'admin123':
            session['logged_in'] = True
            return redirect(url_for('dashboard'))
        else:
            error = "Username atau password salah!"
    return render_template('login.html', error=error)

@app.route('/logout')
def logout():
    # Hancurkan kartu akses session
    session.pop('logged_in', None)
    return redirect(url_for('login'))

# API untuk ESP32 (dan Dummy)
@app.route('/api/sensor-data', methods=['POST'])
def terima_data():
    try:
        data = request.json
        conn = get_db_connection()
        cursor = conn.cursor()
        sql = """INSERT INTO sensor_data 
                 (suhu, kelembaban_udara, kelembaban_tanah, cahaya, level_air, jarak_air, soil_raw, water_raw) 
                 VALUES (%s, %s, %s, %s, %s, %s, %s, %s)"""
                 
        val = (
            data.get('suhu', 0.0), 
            data.get('kelembaban_udara', 0.0), 
            data.get('kel_tanah', 0),      
            data.get('cahaya', 0), 
            data.get('level_air', 0.0), 
            data.get('ultrasonik', 0.0),   
            data.get('soil_raw', 0), 
            data.get('tetes_air', 0)       
        )

        cursor.execute(sql, val)
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({"status": "sukses"}), 200
    except Exception as e:
        return jsonify({"status": "gagal", "pesan": str(e)}), 500

# ========================================================
# API Mengambil data Grafik HANYA PER JAM (Rata-rata)
# ========================================================
@app.route('/api/history', methods=['GET'])
def get_history():
    start_date = request.args.get('start')
    end_date = request.args.get('end')
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if start_date and end_date:
        sql = '''SELECT DATE_FORMAT(waktu, '%Y-%m-%d %H:00:00') as waktu_jam, 
                        ROUND(AVG(kelembaban_tanah), 1), 
                        ROUND(AVG(jarak_air), 1), 
                        ROUND(AVG(water_raw), 0) 
                 FROM sensor_data 
                 WHERE DATE(waktu) >= %s AND DATE(waktu) <= %s 
                 GROUP BY DATE_FORMAT(waktu, '%Y-%m-%d %H:00:00') 
                 ORDER BY waktu_jam ASC'''
        cursor.execute(sql, (start_date, end_date))
    else:
        sql = '''SELECT * FROM (
                    SELECT DATE_FORMAT(waktu, '%Y-%m-%d %H:00:00') as waktu_jam, 
                           ROUND(AVG(kelembaban_tanah), 1), 
                           ROUND(AVG(jarak_air), 1), 
                           ROUND(AVG(water_raw), 0) 
                    FROM sensor_data 
                    GROUP BY DATE_FORMAT(waktu, '%Y-%m-%d %H:00:00') 
                    ORDER BY waktu_jam DESC 
                    LIMIT 24
                 ) AS sub ORDER BY waktu_jam ASC'''
        cursor.execute(sql)
        
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    
    data = {
        "label_waktu": [],
        "kel_tanah": [],
        "ultrasonik": [],
        "tetes_air": []
    }
    
    for row in rows:
        data["label_waktu"].append(row[0] if row[0] else "-")
        data["kel_tanah"].append(float(row[1]) if row[1] is not None else 0)
        data["ultrasonik"].append(float(row[2]) if row[2] is not None else 0.0)
        data["tetes_air"].append(int(row[3]) if row[3] is not None else 0)
        
    return jsonify(data)

# ========================================================
# API Mengambil log HANYA PER JAM (SINKRON ERROR 1055)
# ========================================================
@app.route('/api/logs', methods=['GET'])
def ambil_logs():
    start_date = request.args.get('start')
    end_date = request.args.get('end')
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 🔥 FIX EROR 1055: GROUP BY disamakan format %Y-%m-%d %H:00:00
    if start_date and end_date:
        sql = '''SELECT DATE_FORMAT(waktu, '%Y-%m-%d %H:00:00') as waktu_jam, 
                        ROUND(AVG(kelembaban_tanah), 1), 
                        ROUND(AVG(jarak_air), 1), 
                        ROUND(AVG(water_raw), 0) 
                 FROM sensor_data 
                 WHERE DATE(waktu) >= %s AND DATE(waktu) <= %s 
                 GROUP BY DATE_FORMAT(waktu, '%Y-%m-%d %H:00:00') 
                 ORDER BY waktu_jam DESC'''
        cursor.execute(sql, (start_date, end_date))
    else:
        sql = '''SELECT DATE_FORMAT(waktu, '%Y-%m-%d %H:00:00') as waktu_jam, 
                        ROUND(AVG(kelembaban_tanah), 1), 
                        ROUND(AVG(jarak_air), 1), 
                        ROUND(AVG(water_raw), 0) 
                 FROM sensor_data 
                 GROUP BY DATE_FORMAT(waktu, '%Y-%m-%d %H:00:00') 
                 ORDER BY waktu_jam DESC LIMIT 24'''
        cursor.execute(sql)
        
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    
    logs = []
    for row in rows:
        logs.append({
            "waktu": row[0] if row[0] else "-",
            "kel_tanah": float(row[1]) if row[1] is not None else 0,
            "ultrasonik": float(row[2]) if row[2] is not None else 0.0,
            "tetes_air": int(row[3]) if row[3] is not None else 0
        })
    return jsonify(logs)

# ========================================================
# Fitur Ekspor ke Excel (CSV) (SINKRON ERROR 1055)
# ========================================================
@app.route('/export/csv')
def export_csv():
    start_date = request.args.get('start')
    end_date = request.args.get('end')
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 🔥 FIX EROR 1055: GROUP BY disamakan format %Y-%m-%d %H:00:00
    if start_date and end_date:
        sql = '''SELECT DATE_FORMAT(waktu, '%Y-%m-%d %H:00:00') as waktu_jam, 
                        ROUND(AVG(kelembaban_tanah), 1), 
                        ROUND(AVG(jarak_air), 1), 
                        ROUND(AVG(water_raw), 0) 
                 FROM sensor_data 
                 WHERE DATE(waktu) >= %s AND DATE(waktu) <= %s 
                 GROUP BY DATE_FORMAT(waktu, '%Y-%m-%d %H:00:00') 
                 ORDER BY waktu_jam DESC'''
        cursor.execute(sql, (start_date, end_date))
    else:
        sql = '''SELECT DATE_FORMAT(waktu, '%Y-%m-%d %H:00:00') as waktu_jam, 
                        ROUND(AVG(kelembaban_tanah), 1), 
                        ROUND(AVG(jarak_air), 1), 
                        ROUND(AVG(water_raw), 0) 
                 FROM sensor_data 
                 GROUP BY DATE_FORMAT(waktu, '%Y-%m-%d %H:00:00') 
                 ORDER BY waktu_jam DESC'''
        cursor.execute(sql)
        
    rows = cursor.fetchall()
    
    def generate():
        data = io.StringIO()
        writer = csv.writer(data)
        writer.writerow(['Waktu', 'Kelembaban Tanah (%)', 'Jarak Ultrasonik (cm)', 'Level Air Analog (Raw)'])
        yield data.getvalue()
        data.seek(0)
        data.truncate(0)

        for row in rows:
            writer.writerow(row)
            yield data.getvalue()
            data.seek(0)
            data.truncate(0)

    response = Response(generate(), mimetype='text/csv')
    filename = f"laporan_tembikar_perjam_{start_date}_sd_{end_date}.csv" if start_date else "laporan_semua_data_tembikar_perjam.csv"
    response.headers.set("Content-Disposition", "attachment", filename=filename)
    return response

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8003, debug=True)