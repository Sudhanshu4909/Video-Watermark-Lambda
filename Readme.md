# Video Watermark Lambda Functions

A serverless video watermarking solution using AWS Lambda with both Python and Node.js implementations. Adds custom username watermarks and logo overlays to videos stored in S3.

## Features

- **Dual Implementation**: Both Python (OpenCV/PIL) and Node.js (FFmpeg) versions
- **Custom Watermarks**: Adds `@username` text watermarks to videos
- **Logo Integration**: Overlays transparent PNG logos on videos
- **S3 Integration**: Downloads, processes, and uploads videos directly from/to S3
- **Responsive Design**: Adapts watermark positioning based on video dimensions (landscape/portrait)
- **Docker Support**: Containerized deployment with all dependencies included

## Architecture

### Python Implementation (`video_watermark.py`)
- Uses OpenCV for video processing and PIL for text rendering
- Custom Roboto font integration
- Frame-by-frame processing with watermark overlay
- Right-center positioning for logo and username

### Node.js Implementation (`video_watermark.js`)
- Uses FFmpeg for efficient video processing
- Filter complex chains for logo and text overlay
- Hardware-accelerated processing
- Fallback methods for error handling

## Prerequisites

### Assets Required
```
assets/
└── ic_app_icon_transparent_for_black_bg.png

fonts/
└── Roboto/
    └── static/
        ├── Roboto-Regular.ttf
        ├── Roboto-Medium.ttf
        └── Roboto-Bold.ttf
```

### Lambda Layers (Python)
- NumPy layer
- OpenCV layer  
- Pillow layer

### Lambda Layers (Node.js)
- FFmpeg binary layer

## Deployment

### Using Docker
```bash
# Build the container
docker build -t video-watermark-lambda .

# Deploy to AWS Lambda (using AWS CLI or CDK)
```

### Direct Deployment
1. Package dependencies into Lambda layers
2. Upload function code with assets
3. Configure environment variables and permissions

## Usage

### Event Structure
```json
{
  "bucket_name": "your-s3-bucket",
  "s3_key": "path/to/video.mp4",
  "username": "johndoe"
}
```

### Response Format
```json
{
  "statusCode": 200,
  "body": {
    "message": "Video watermarked successfully",
    "watermarked_s3_key": "path/to/video_watermarked.mp4",
    "execution_time": 45.2,
    "logo_included": true
  }
}
```

## Configuration

### Watermark Positioning
- **Logo**: Right-center with 2% margin from edges
- **Text**: Above logo with responsive font sizing
- **Sizing**: Logo scales to 15% (landscape) or 12% (portrait) of video dimensions

### Font Sizing
- Minimum font size: 24px
- Responsive sizing: 3% of video width
- Roboto Medium weight for optimal readability

## Performance

- **Python**: Frame-by-frame processing, ~1-2 minutes for 1080p video
- **Node.js**: FFmpeg hardware acceleration, ~30-60 seconds for 1080p video
- **Memory**: 1024MB recommended minimum
- **Timeout**: 15 minutes maximum

## Error Handling

- Graceful fallbacks for missing assets
- Automatic cleanup of temporary files
- Detailed logging for debugging
- Multiple retry strategies for video processing

## Supported Formats

- **Input**: MP4, AVI, MOV, MKV
- **Output**: MP4 (H.264)
- **Logo**: PNG with transparency support

## IAM Permissions Required

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:PutObject"
      ],
      "Resource": "arn:aws:s3:::your-bucket/*"
    }
  ]
}
```

## Local Development

### Python
```bash
python video_watermark.py
```

### Node.js
```bash
node -e "require('./video_watermark.js').handler({bucket_name: 'test', s3_key: 'video.mp4', username: 'test'}, {})"
```

## Troubleshooting

- **Import Errors**: Ensure all Lambda layers are properly configured
- **Font Issues**: Verify Roboto fonts are in correct directory structure
- **Memory Issues**: Increase Lambda memory allocation for large videos
- **Timeout**: Adjust Lambda timeout based on video length and complexity
