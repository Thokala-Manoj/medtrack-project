from flask import Flask, request, jsonify, render_template
import boto3
from boto3.dynamodb.conditions import Key
from datetime import datetime
import uuid

# ------------------- AWS CONFIG -------------------
AWS_REGION = "ap-south-1"
dynamodb = boto3.resource('dynamodb', region_name=AWS_REGION)
sns = boto3.client('sns', region_name=AWS_REGION)

# SNS Topic ARN for notifications (replace with your topic ARN)
SNS_TOPIC_ARN = "arn:aws:sns:ap-south-1:123456789012:BookRequests"

# ------------------- FLASK APP -------------------
app = Flask(__name__)

# ------------------- CREATE DYNAMODB TABLES IF NOT EXIST -------------------
def create_tables():
    existing_tables = dynamodb.meta.client.list_tables()['TableNames']

    if 'Patients' not in existing_tables:
        dynamodb.create_table(
            TableName='Patients',
            KeySchema=[{'AttributeName': 'patient_id', 'KeyType': 'HASH'}],
            AttributeDefinitions=[{'AttributeName': 'patient_id', 'AttributeType': 'S'}],
            ProvisionedThroughput={'ReadCapacityUnits': 5, 'WriteCapacityUnits': 5}
        )
    if 'Doctors' not in existing_tables:
        dynamodb.create_table(
            TableName='Doctors',
            KeySchema=[{'AttributeName': 'doctor_id', 'KeyType': 'HASH'}],
            AttributeDefinitions=[{'AttributeName': 'doctor_id', 'AttributeType': 'S'}],
            ProvisionedThroughput={'ReadCapacityUnits': 5, 'WriteCapacityUnits': 5}
        )
    if 'Appointments' not in existing_tables:
        dynamodb.create_table(
            TableName='Appointments',
            KeySchema=[{'AttributeName': 'appointment_id', 'KeyType': 'HASH'}],
            AttributeDefinitions=[{'AttributeName': 'appointment_id', 'AttributeType': 'S'}],
            ProvisionedThroughput={'ReadCapacityUnits': 5, 'WriteCapacityUnits': 5}
        )
    if 'Medications' not in existing_tables:
        dynamodb.create_table(
            TableName='Medications',
            KeySchema=[{'AttributeName': 'medication_id', 'KeyType': 'HASH'}],
            AttributeDefinitions=[{'AttributeName': 'medication_id', 'AttributeType': 'S'}],
            ProvisionedThroughput={'ReadCapacityUnits': 5, 'WriteCapacityUnits': 5}
        )

create_tables()

# ------------------- TABLE REFERENCES -------------------
patients_table = dynamodb.Table('Patients')
doctors_table = dynamodb.Table('Doctors')
appointments_table = dynamodb.Table('Appointments')
medications_table = dynamodb.Table('Medications')

# ------------------- HELPER FUNCTION -------------------
def send_notification(message):
    sns.publish(TopicArn=SNS_TOPIC_ARN, Message=message)

# ------------------- TEMPLATE ROUTES -------------------
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/patients_page')
def patients_page():
    response = patients_table.scan()
    patients = response.get('Items', [])
    return render_template('patients.html', patients=patients)

@app.route('/doctors_page')
def doctors_page():
    response = doctors_table.scan()
    doctors = response.get('Items', [])
    return render_template('doctors.html', doctors=doctors)

@app.route('/appointments_page')
def appointments_page():
    response = appointments_table.scan()
    appointments = response.get('Items', [])
    return render_template('appointments.html', appointments=appointments)

@app.route('/medications_page')
def medications_page():
    response = medications_table.scan()
    medications = response.get('Items', [])
    return render_template('medications.html', medications=medications)

# ------------------- PATIENT API -------------------
@app.route('/patients', methods=['POST'])
def api_add_patient():
    data = request.get_json()
    if not data or 'name' not in data or 'age' not in data or 'gender' not in data:
        return jsonify({"message": "Missing required fields"}), 400

    patient_id = str(uuid.uuid4())
    patients_table.put_item(Item={
        'patient_id': patient_id,
        'name': data['name'],
        'age': data['age'],
        'gender': data['gender']
    })
    return jsonify({"message": "Patient added successfully", "patient_id": patient_id}), 201

@app.route('/patients/<patient_id>', methods=['GET'])
def api_get_patient(patient_id):
    response = patients_table.get_item(Key={'patient_id': patient_id})
    if 'Item' in response:
        return jsonify(response['Item'])
    return jsonify({"message": "Patient not found"}), 404

# ------------------- DOCTOR API -------------------
@app.route('/doctors', methods=['POST'])
def api_add_doctor():
    data = request.get_json()
    doctor_id = str(uuid.uuid4())
    doctors_table.put_item(Item={
        'doctor_id': doctor_id,
        'name': data['name'],
        'specialization': data['specialization']
    })
    return jsonify({"message": "Doctor added", "doctor_id": doctor_id}), 201

@app.route('/doctors/<doctor_id>', methods=['GET'])
def api_get_doctor(doctor_id):
    response = doctors_table.get_item(Key={'doctor_id': doctor_id})
    if 'Item' in response:
        return jsonify(response['Item'])
    return jsonify({"message": "Doctor not found"}), 404

# ------------------- APPOINTMENT API -------------------
@app.route('/appointments', methods=['POST'])
def api_add_appointment():
    data = request.get_json()
    appointment_id = str(uuid.uuid4())
    appointments_table.put_item(Item={
        'appointment_id': appointment_id,
        'patient_id': data['patient_id'],
        'doctor_id': data['doctor_id'],
        'date': data.get('date', str(datetime.utcnow())),
        'status': data.get('status', 'Scheduled')
    })
    send_notification(f"New appointment scheduled for patient {data['patient_id']}")
    return jsonify({"message": "Appointment added", "appointment_id": appointment_id}), 201

@app.route('/appointments/<appointment_id>', methods=['GET'])
def api_get_appointment(appointment_id):
    response = appointments_table.get_item(Key={'appointment_id': appointment_id})
    if 'Item' in response:
        return jsonify(response['Item'])
    return jsonify({"message": "Appointment not found"}), 404

# ------------------- MEDICATION API -------------------
@app.route('/medications', methods=['POST'])
def api_add_medication():
    data = request.get_json()
    medication_id = str(uuid.uuid4())
    medications_table.put_item(Item={
        'medication_id': medication_id,
        'patient_id': data['patient_id'],
        'name': data['name'],
        'dosage': data['dosage'],
        'start_date': data['start_date'],
        'end_date': data['end_date']
    })
    return jsonify({"message": "Medication added", "medication_id": medication_id}), 201

@app.route('/medications/<medication_id>', methods=['GET'])
def api_get_medication(medication_id):
    response = medications_table.get_item(Key={'medication_id': medication_id})
    if 'Item' in response:
        return jsonify(response['Item'])
    return jsonify({"message": "Medication not found"}), 404

# ------------------- RUN APP -------------------
if __name__ == "__main__":
    app.run(host='0.0.0.0', port=5000, debug=True)  