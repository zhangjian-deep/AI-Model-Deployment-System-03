
import os
import json
import pickle
import pandas as pd
from flask import Flask, request, jsonify, render_template, send_file
from flask_cors import CORS
import numpy as np
import joblib
from werkzeug.utils import secure_filename
import zipfile
import shutil

app = Flask(__name__)
CORS(app)

# 配置
UPLOAD_FOLDER = 'uploads'
MODEL_FOLDER = 'models'
ALLOWED_EXTENSIONS = {'pkl', 'joblib', 'zip'}

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MODEL_FOLDER'] = MODEL_FOLDER

# 确保必要的目录存在
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(MODEL_FOLDER, exist_ok=True)

# 全局变量存储加载的模型
loaded_models = {}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def load_model(model_path):
    """加载模型文件"""
    try:
        if model_path.endswith('.pkl'):
            with open(model_path, 'rb') as f:
                model = pickle.load(f)
        elif model_path.endswith('.joblib'):
            model = joblib.load(model_path)
        else:
            raise ValueError("不支持的模型格式")
        return model
    except Exception as e:
        raise Exception(f"模型加载失败: {str(e)}")

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/models', methods=['GET'])
def list_models():
    """列出所有已部署的模型"""
    models = []
    for filename in os.listdir(MODEL_FOLDER):
        if filename.endswith(('.pkl', '.joblib')):
            file_path = os.path.join(MODEL_FOLDER, filename)
            stat = os.stat(file_path)
            models.append({
                'name': filename,
                'size': stat.st_size,
                'modified': stat.st_mtime
            })
    return jsonify(models)

@app.route('/api/models', methods=['POST'])
def upload_model():
    """上传并部署新模型"""
    if 'model' not in request.files:
        return jsonify({'error': '没有模型文件'}), 400
    
    file = request.files['model']
    if file.filename == '':
        return jsonify({'error': '未选择文件'}), 400
    
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(file_path)
        
        # 移动到模型目录
        model_path = os.path.join(app.config['MODEL_FOLDER'], filename)
        shutil.move(file_path, model_path)
        
        # 尝试加载模型
        try:
            model = load_model(model_path)
            loaded_models[filename] = model
            return jsonify({'message': '模型部署成功', 'model_name': filename}), 201
        except Exception as e:
            # 如果加载失败，删除文件
            os.remove(model_path)
            return jsonify({'error': str(e)}), 400
    else:
        return jsonify({'error': '不支持的文件格式'}), 400

@app.route('/api/models/<model_name>', methods=['DELETE'])
def delete_model(model_name):
    """删除已部署的模型"""
    model_path = os.path.join(app.config['MODEL_FOLDER'], model_name)
    if os.path.exists(model_path):
        os.remove(model_path)
        if model_name in loaded_models:
            del loaded_models[model_name]
        return jsonify({'message': '模型删除成功'}), 200
    else:
        return jsonify({'error': '模型不存在'}), 404

@app.route('/api/models/<model_name>/predict', methods=['POST'])
def predict(model_name):
    """使用指定模型进行预测"""
    if model_name not in loaded_models:
        # 尝试加载模型
        model_path = os.path.join(app.config['MODEL_FOLDER'], model_name)
        if not os.path.exists(model_path):
            return jsonify({'error': '模型不存在'}), 404
        try:
            model = load_model(model_path)
            loaded_models[model_name] = model
        except Exception as e:
            return jsonify({'error': str(e)}), 400
    
    model = loaded_models[model_name]
    
    try:
        # 获取输入数据
        data = request.get_json()
        if not data:
            return jsonify({'error': '无效的输入数据'}), 400
        
        # 处理输入数据
        if isinstance(data, list):
            # 假设是特征列表
            input_data = np.array(data).reshape(1, -1)
        elif isinstance(data, dict) and 'features' in data:
            # 假设是包含特征的字典
            input_data = np.array(data['features']).reshape(1, -1)
        else:
            return jsonify({'error': '不支持的数据格式'}), 400
        
        # 进行预测
        prediction = model.predict(input_data)
        
        # 返回结果
        result = {
            'model': model_name,
            'prediction': prediction.tolist(),
            'input_shape': input_data.shape
        }
        
        # 如果模型支持概率预测
        if hasattr(model, 'predict_proba'):
            probabilities = model.predict_proba(input_data)
            result['probabilities'] = probabilities.tolist()
        
        return jsonify(result)
    
    except Exception as e:
        return jsonify({'error': f'预测失败: {str(e)}'}), 500

@app.route('/api/models/<model_name>/info', methods=['GET'])
def model_info(model_name):
    """获取模型信息"""
    model_path = os.path.join(app.config['MODEL_FOLDER'], model_name)
    if not os.path.exists(model_path):
        return jsonify({'error': '模型不存在'}), 404
    
    try:
        # 获取文件信息
        stat = os.stat(model_path)
        info = {
            'name': model_name,
            'size': stat.st_size,
            'modified': stat.st_mtime,
            'loaded': model_name in loaded_models
        }
        
        # 如果模型已加载，获取更多信息
        if model_name in loaded_models:
            model = loaded_models[model_name]
            info['model_type'] = type(model).__name__
            if hasattr(model, 'n_features_in_'):
                info['n_features'] = model.n_features_in_
        
        return jsonify(info)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
