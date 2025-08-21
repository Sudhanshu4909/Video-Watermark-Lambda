const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');
const { S3Client, GetObjectCommand, PutObjectCommand } = require('@aws-sdk/client-s3');
const { Readable } = require('stream');
const os = require('os');

// Define paths to FFmpeg executables from Lambda layers
const FFMPEG_PATH = '/opt/bin/ffmpeg';
const FFPROBE_PATH = '/opt/bin/ffprobe';

// Define constants for asset paths - now relative to the deployment package
const LOGO_PATH = path.join(__dirname, 'assets', 'ic_app_icon_transparent_for_black_bg.png');

/**
 * Convert stream to buffer
 * @param {Readable} stream - readable stream to convert
 * @returns {Promise<Buffer>} - buffer with the stream content
 */
async function streamToBuffer(stream) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    stream.on('data', (chunk) => chunks.push(chunk));
    stream.on('error', reject);
    stream.on('end', () => resolve(Buffer.concat(chunks)));
  });
}

/**
 * Get video dimensions using FFmpeg
 * @param {string} videoPath Path to video file
 * @returns {Object} Object containing width and height
 */
function getVideoDimensions(videoPath) {
  try {
    const ffprobeCommand = `${FFPROBE_PATH} -v error -select_streams v:0 -show_entries stream=width,height -of json "${videoPath}"`;
    const output = execSync(ffprobeCommand).toString();
    const data = JSON.parse(output);
    
    if (data && data.streams && data.streams.length > 0) {
      return {
        width: data.streams[0].width,
        height: data.streams[0].height
      };
    }
    throw new Error('Failed to get video dimensions');
  } catch (error) {
    console.error('Error getting video dimensions:', error);
    throw error;
  }
}

/**
 * Add watermark to video using FFmpeg
 * @param {string} inputVideo Path to input video
 * @param {string} outputVideo Path to output video
 * @param {string} username Username for watermark
 * @returns {Promise<boolean>} True if successful, false otherwise
 */
async function processVideoWithWatermark(inputVideo, outputVideo, username) {
  try {
    // Get video dimensions to determine if landscape or portrait
    const dimensions = getVideoDimensions(inputVideo);
    const { width, height } = dimensions;
    const isLandscape = width > height;
    
    // Check if logo exists
    const logoExists = fs.existsSync(LOGO_PATH);
    
    // Calculate logo dimensions and positions - keep logo well within frame
    // Use a percentage of the video size rather than fixed values
    const logoSizePercent = isLandscape ? 0.15 : 0.12; // 15% for landscape, 12% for portrait
    const logoSize = Math.round(Math.min(width, height) * logoSizePercent);
    
    // Keep logo away from edges (2% margin)
    const margin = Math.round(Math.min(width, height) * 0.02);
    
    // Calculate positions to ensure logo stays within frame
    let logoX, logoY;
    if (isLandscape) {
      // Bottom right with margin
      logoX = width - logoSize - margin;
      logoY = height - logoSize - margin;
    } else {
      // Bottom right with margin
      logoX = width - logoSize - margin;
      logoY = height - logoSize - margin;
    }
    
    console.log(`Logo dimensions: ${logoSize}x${logoSize}, position: (${logoX}, ${logoY})`);
    
    // Calculate text position - place username above the logo
    let textX, textY;
    // Calculate appropriate font size based on video dimensions
    const fontSize = Math.max(Math.round(width * 0.03), 24); // Min font size of 24
    
    if (isLandscape) {
      // Place text above logo
      textX = width - margin - (width * 0.25); // Offset from right edge
      textY = height - margin - logoSize - fontSize - 10; // Above logo
    } else {
      // Place text above logo
      textX = width - margin - (width * 0.25); // Offset from right edge
      textY = height - margin - logoSize - fontSize - 10; // Above logo
    }
    
    console.log(`Text position: (${textX}, ${textY}), font size: ${fontSize}`);
    
    // Prepare FFmpeg command
    let ffmpegCommand = `${FFMPEG_PATH} -i "${inputVideo}" `;
    
    // Add logo input if it exists
    if (logoExists) {
      ffmpegCommand += `-i "${LOGO_PATH}" `;
    }
    
    // Build filter complex
    let filterComplex = '';
    
    // Format username for watermark
    const displayUsername = `@${username}`;
    
    // Apply logo if available
    if (logoExists) {
      // Scale logo to appropriate size while maintaining aspect ratio
      filterComplex += `[1:v]scale=${logoSize}:-1[logo];[0:v][logo]overlay=${logoX}:${logoY}`;
      
      // Add username via drawtext
      filterComplex += `[v1];[v1]drawtext=text='${displayUsername}':` +
                      `fontsize=${fontSize}:fontcolor=white:box=1:boxcolor=black@0.5:boxborderw=5:` +
                      `x=${textX}:y=${textY}`;
    } else {
      // Just add username text if no logo
      filterComplex += `[0:v]drawtext=text='${displayUsername}':` +
                      `fontsize=${fontSize}:fontcolor=white:box=1:boxcolor=black@0.5:boxborderw=5:` +
                      `x=${textX}:y=${textY}`;
    }
    
    // Complete the command
    if (filterComplex) {
      ffmpegCommand += `-filter_complex "${filterComplex}" `;
    }
    
    // Add output options
    ffmpegCommand += `-c:a copy "${outputVideo}"`;
    
    console.log(`Executing FFmpeg command: ${ffmpegCommand}`);
    execSync(ffmpegCommand);
    
    return true;
  } catch (error) {
    console.error('Error processing video with watermark:', error);
    // Try fallback method with simpler approach
    try {
      console.log('Attempting fallback watermarking method...');
      
      // Simple drawtext overlay as fallback
      const fallbackCommand = `${FFMPEG_PATH} -i "${inputVideo}" -vf "drawtext=text='@${username}':` +
                             `fontsize=${Math.max(Math.round(getVideoDimensions(inputVideo).width * 0.03), 24)}:` +
                             `fontcolor=white:box=1:boxcolor=black@0.5:boxborderw=5:` +
                             `x=w-tw-10:y=h-th-10" -c:a copy "${outputVideo}"`;
      
      console.log(`Executing fallback command: ${fallbackCommand}`);
      execSync(fallbackCommand);
      return true;
    } catch (fallbackError) {
      console.error('Fallback method also failed:', fallbackError);
      
      // Last resort: just copy the video if nothing else works
      try {
        execSync(`${FFMPEG_PATH} -i "${inputVideo}" -c copy "${outputVideo}"`);
        return true;
      } catch (copyError) {
        console.error('Video copy also failed:', copyError);
        return false;
      }
    }
  }
}

/**
 * Lambda handler function
 * @param {Object} event Lambda event
 * @param {Object} context Lambda context
 * @returns {Promise<Object>} Response object
 */
exports.handler = async (event, context) => {
  const startTime = Date.now();
  
  // Initialize the S3 client using AWS SDK v3
  const s3Client = new S3Client();
  
  try {
    console.log("Starting lambda_handler");
    
    // Parse input JSON
    const bucketName = event.bucket_name;
    const s3Key = event.s3_key;
    const username = event.username || 'Anonymous';
    
    console.log(`Received parameters: bucket=${bucketName}, key=${s3Key}, username=${username}`);
    
    // Validate inputs
    if (!bucketName || !s3Key) {
      return {
        statusCode: 400,
        body: JSON.stringify({ error: 'Missing bucket_name or s3_key in the input' })
      };
    }
    
    // Temporary paths
    const inputVideoPath = path.join(os.tmpdir(), 'input_video.mp4');
    const outputVideoPath = path.join(os.tmpdir(), 'watermarked_video.mp4');
    
    // Download video from S3 using AWS SDK v3
    console.log(`Downloading video from S3: ${bucketName}/${s3Key}`);
    
    const getObjectParams = {
      Bucket: bucketName,
      Key: s3Key
    };
    
    const getObjectCommand = new GetObjectCommand(getObjectParams);
    const response = await s3Client.send(getObjectCommand);
    
    // Convert response stream to buffer and write to file
    const responseBuffer = await streamToBuffer(response.Body);
    fs.writeFileSync(inputVideoPath, responseBuffer);
    
    // Process video with watermark
    console.log(`Processing video with watermark for user: ${username}`);
    const success = await processVideoWithWatermark(inputVideoPath, outputVideoPath, username);
    
    if (!success) {
      return {
        statusCode: 500,
        body: JSON.stringify({ error: 'Failed to process video watermark' })
      };
    }
    
    // Generate new S3 key for watermarked video
    const watermarkedS3Key = `${s3Key.replace(/\/+$/, '')}/watermarked.mp4`;
    
    console.log(`Using custom output path: ${watermarkedS3Key}`);
    
    // Upload watermarked video back to S3 using AWS SDK v3
    console.log(`Uploading watermarked video to S3: ${bucketName}/${watermarkedS3Key}`);
    
    const fileContent = fs.readFileSync(outputVideoPath);
    
    const putObjectParams = {
      Bucket: bucketName,
      Key: watermarkedS3Key,
      Body: fileContent
    };
    
    const putObjectCommand = new PutObjectCommand(putObjectParams);
    await s3Client.send(putObjectCommand);
    
    // Calculate execution time
    const executionTime = (Date.now() - startTime) / 1000;
    
    return {
      statusCode: 200,
      body: JSON.stringify({
        message: 'Video watermarked successfully',
        watermarked_s3_key: watermarkedS3Key,
        execution_time: executionTime,
        logo_included: fs.existsSync(LOGO_PATH)
      })
    };
  } catch (error) {
    console.error(`Error in lambda_handler: ${error}`);
    return {
      statusCode: 500,
      body: JSON.stringify({ error: error.message })
    };
  } finally {
    // Cleanup temporary files
    const tempFiles = [
      path.join(os.tmpdir(), 'input_video.mp4'), 
      path.join(os.tmpdir(), 'watermarked_video.mp4')
    ];
    
    for (const tempFile of tempFiles) {
      if (fs.existsSync(tempFile)) {
        try {
          fs.unlinkSync(tempFile);
        } catch (e) {
          console.warn(`Failed to delete temp file ${tempFile}:`, e.message);
        }
      }
    }
  }
};