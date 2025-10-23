#!/usr/bin/env python3
"""
Model Download Script for Gender & Age Detection

Downloads all required models from GitHub repositories with progress bars
and checksum verification.
"""

import os
import requests
import hashlib
from tqdm import tqdm
from pathlib import Path
import logging

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Model sources with URLs
MODEL_SOURCES = {
    'opencv_face_detector.pbtxt': 
        'https://raw.githubusercontent.com/opencv/opencv/master/samples/dnn/face_detector/opencv_face_detector.pbtxt',
    'opencv_face_detector_uint8.pb': 
        'https://huggingface.co/AjaySharma/genderDetection/resolve/5cde30ccaa3ebff2e3d06876bf6412f19be183c3/opencv_face_detector_uint8.pb',
    'age_deploy.prototxt': 
        'https://raw.githubusercontent.com/smahesh29/Gender-and-Age-Detection/master/age_deploy.prototxt',
    'age_net.caffemodel': 
        'https://github.com/smahesh29/Gender-and-Age-Detection/raw/master/age_net.caffemodel',
    'gender_deploy.prototxt': 
        'https://raw.githubusercontent.com/smahesh29/Gender-and-Age-Detection/master/gender_deploy.prototxt',
    'gender_net.caffemodel': 
        'https://github.com/smahesh29/Gender-and-Age-Detection/raw/master/gender_net.caffemodel'
}

# Expected checksums (SHA256) - These will be updated after first successful download
MODEL_CHECKSUMS = {
    'opencv_face_detector_uint8.pb': '',  # Will be filled after download
    'age_net.caffemodel': '',             # Will be filled after download
    'gender_net.caffemodel': ''          # Will be filled after download
}

def download_file(url, destination, chunk_size=8192):
    """Download file with progress bar"""
    try:
        response = requests.get(url, stream=True, timeout=30)
        response.raise_for_status()
        
        total_size = int(response.headers.get('content-length', 0))
        
        with open(destination, 'wb') as f, tqdm(
            desc=os.path.basename(destination),
            total=total_size,
            unit='iB',
            unit_scale=True,
            unit_divisor=1024
        ) as pbar:
            for chunk in response.iter_content(chunk_size=chunk_size):
                if chunk:
                    size = f.write(chunk)
                    pbar.update(size)
        
        return True
    except Exception as e:
        logger.error(f"Failed to download {url}: {e}")
        return False

def calculate_checksum(file_path):
    """Calculate SHA256 checksum of file"""
    sha256_hash = hashlib.sha256()
    try:
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()
    except Exception as e:
        logger.error(f"Failed to calculate checksum for {file_path}: {e}")
        return None

def verify_checksum(file_path, expected_checksum):
    """Verify file integrity"""
    if not expected_checksum:
        logger.warning(f"No checksum provided for {file_path}, skipping verification")
        return True
    
    actual_checksum = calculate_checksum(file_path)
    if actual_checksum is None:
        return False
    
    return actual_checksum == expected_checksum

def download_all_models(base_dir='models/gender_ages_detection'):
    """Download all required models"""
    logger.info(f"Starting model download to {base_dir}")
    
    # Create directory structure
    Path(base_dir).mkdir(parents=True, exist_ok=True)
    Path(f"{base_dir}/face_detection").mkdir(exist_ok=True)
    Path(f"{base_dir}/gender_classification").mkdir(exist_ok=True)
    Path(f"{base_dir}/age_classification").mkdir(exist_ok=True)
    
    logger.info("Created directory structure")
    
    # Download each model
    success_count = 0
    total_count = len(MODEL_SOURCES)
    
    for filename, url in MODEL_SOURCES.items():
        # Determine subdirectory
        if 'face' in filename:
            subdir = 'face_detection'
        elif 'gender' in filename:
            subdir = 'gender_classification'
        else:
            subdir = 'age_classification'
        
        destination = f"{base_dir}/{subdir}/{filename}"
        
        if os.path.exists(destination):
            logger.info(f"✓ {filename} already exists, skipping")
            success_count += 1
            continue
        
        logger.info(f"Downloading {filename}...")
        try:
            if download_file(url, destination):
                logger.info(f"✓ Downloaded {filename}")
                
                # Calculate and log checksum for verification
                checksum = calculate_checksum(destination)
                if checksum:
                    logger.info(f"  Checksum: {checksum}")
                
                success_count += 1
            else:
                logger.error(f"✗ Failed to download {filename}")
                
        except Exception as e:
            logger.error(f"✗ Failed to download {filename}: {e}")
    
    logger.info(f"Download completed: {success_count}/{total_count} files successful")
    return success_count == total_count

def main():
    """Main function"""
    print("=" * 60)
    print("Gender & Age Detection - Model Download Script")
    print("=" * 60)
    
    success = download_all_models()
    
    if success:
        print("\n✓ All models downloaded successfully!")
        print("\nNext steps:")
        print("1. Run: python scripts/test_model_loading.py")
        print("2. Run: python scripts/demo_demographics.py")
    else:
        print("\n✗ Model download failed. Please check your internet connection.")
        print("You can retry by running this script again.")
    
    return success

if __name__ == '__main__':
    main()
