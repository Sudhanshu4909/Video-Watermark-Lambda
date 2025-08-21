# Use AWS Lambda Python 3.10 base image
FROM public.ecr.aws/lambda/python:3.10

# Install system dependencies required for OpenCV and Pillow
RUN yum update -y && \
    yum install -y \
    gcc \
    python3-devel \
    libffi-devel \
    openssl-devel \
    sqlite-devel \
    cmake \
    zlib-devel \
    libjpeg-devel \
    libpng-devel \
    freetype-devel \
    libwebp-devel \
    openblas-devel \
    atlas-devel \
    opencv-devel \
    && yum clean all && rm -rf /var/cache/yum

# Create necessary directories for fonts and assets
RUN mkdir -p /opt/fonts/Roboto/static /opt/assets

# Copy Roboto fonts (ensure you have these in a local 'fonts' directory)
COPY fonts/Roboto/static/*.ttf /opt/fonts/Roboto/static/

# Copy logo (ensure you have your logo in a local 'assets' directory)
COPY assets/ic_app_icon_transparent_for_black_bg.png /opt/assets/

# Copy requirements file
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy the Lambda function code
COPY video_watermark.py ${LAMBDA_TASK_ROOT}/

# Set the CMD to the Lambda handler
CMD [ "video_watermark.lambda_handler" ]