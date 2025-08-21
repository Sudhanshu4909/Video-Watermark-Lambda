#!/bin/bash

# Exit on any error
set -e

# Create clean working directories
rm -rf build layers lambda_package
mkdir -p build/numpy-pillow/python/lib/python3.10/site-packages
mkdir -p build/opencv-boto3/python/lib/python3.10/site-packages
mkdir -p build/assets/opt/assets
mkdir -p build/fonts/opt/fonts/Roboto/static
mkdir -p layers
mkdir -p lambda_package

# Function to clean up temporary files
cleanup() {
    echo "Cleaning up temporary files..."
    rm -rf build
}
trap cleanup EXIT

# Create a virtual environment and install dependencies
python3 -m venv venv
source venv/bin/activate

# Install dependencies in two separate layers to stay under the 50MB limit
echo "Installing NumPy and Pillow in first layer..."
pip install --no-cache-dir numpy Pillow -t build/numpy-pillow/python/lib/python3.10/site-packages

echo "Installing OpenCV and boto3 in second layer..."
pip install --no-cache-dir opencv-python-headless boto3 -t build/opencv-boto3/python/lib/python3.10/site-packages

# Deactivate virtual environment
deactivate
rm -rf venv

# List all packages in each directory for debugging
echo "Listing packages in numpy-pillow directory:"
find build/numpy-pillow -type d -name "*.dist-info" | sort

echo "Listing packages in opencv-boto3 directory:"
find build/opencv-boto3 -type d -name "*.dist-info" | sort

# Check zip sizes before creating
echo "Estimating layer sizes (uncompressed)..."
du -sh build/numpy-pillow
du -sh build/opencv-boto3

# Create NumPy-Pillow layer zip
echo "Creating NumPy-Pillow layer..."
cd build/numpy-pillow
zip -r9 ../../layers/numpy_pillow_layer.zip .
cd ../..

# Create OpenCV-boto3 layer zip
echo "Creating OpenCV-boto3 layer..."
cd build/opencv-boto3
zip -r9 ../../layers/opencv_boto3_layer.zip .
cd ../..

# Report zip sizes
echo "Checking final zip sizes..."
ls -lh layers/numpy_pillow_layer.zip
ls -lh layers/opencv_boto3_layer.zip

# Create Roboto Fonts layer
echo "Creating Roboto Fonts layer..."
cp -r fonts/Roboto/static/*.ttf build/fonts/opt/fonts/Roboto/static/
cd build/fonts
zip -r9 ../../layers/roboto_fonts_layer.zip .
cd ../..

# Create Logo Assets layer
echo "Creating Logo Assets layer..."
cp assets/ic_app_icon_transparent_for_black_bg.png build/assets/opt/assets/
cd build/assets
zip -r9 ../../layers/logo_assets_layer.zip .
cd ../..

# Prepare Lambda function package
echo "Creating Lambda function package..."