# ORB-SLAM3 (RGB-D) for the identical-floor recordings: v1.0 at 4452a3c with orbslam3.patch (C++14 for Pangolin 0.8,
# each loop and merge printed with its two keyframes' stamps, every keyframe of every map saved, rgbd_summit: rgbd_tum
# without the viewer) and three fixes to loop closing, each of which ended runs on these recordings: an endless loop of
# OptimizeEssentialGraph after a map merge (a hang), g2o dereferencing an edge to a keyframe left out of the essential
# graph (a crash), and Sim3Solver passing a NaN rotation from degenerate points to Sophus (an abort).
# Built without upstream's -march=native: with Eigen 3.4 it crashes ("double free or corruption") as the first map is
# created.
#
#   docker build -t orbslam3-summit experiments/baselines/run/orbslam3
FROM ubuntu:22.04
ARG DEBIAN_FRONTEND=noninteractive
ARG JOBS=4
RUN apt-get update && apt-get install -y --no-install-recommends \
      build-essential cmake git ca-certificates pkg-config python3 libeigen3-dev libopencv-dev libboost-serialization-dev \
      libssl-dev libglew-dev libepoxy-dev libgl1-mesa-dev libegl1-mesa-dev libwayland-dev libxkbcommon-dev \
      wayland-protocols \
    && rm -rf /var/lib/apt/lists/*
RUN git clone https://github.com/stevenlovegrove/Pangolin.git /opt/Pangolin && cd /opt/Pangolin \
    && git checkout v0.8 \
    && cmake -B build -DCMAKE_BUILD_TYPE=Release -DBUILD_EXAMPLES=OFF -DBUILD_TOOLS=OFF -DBUILD_PANGOLIN_PYTHON=OFF \
    && cmake --build build -j${JOBS} && cmake --install build && ldconfig
COPY orbslam3.patch /opt/orbslam3.patch
RUN git clone https://github.com/UZ-SLAMLab/ORB_SLAM3.git /opt/ORB_SLAM3 && cd /opt/ORB_SLAM3 \
    && git checkout 4452a3c4ab75b1cde34e5505a36ec3f9edcdc4c4 && git apply /opt/orbslam3.patch \
    && sed -i 's/-march=native//' CMakeLists.txt Thirdparty/g2o/CMakeLists.txt Thirdparty/DBoW2/CMakeLists.txt \
    && for d in DBoW2 g2o Sophus; do \
         cmake -S Thirdparty/$d -B Thirdparty/$d/build -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTS=OFF \
         && cmake --build Thirdparty/$d/build -j${JOBS}; done \
    && cd Vocabulary && tar -xf ORBvoc.txt.tar.gz && cd .. \
    && cmake -B build -DCMAKE_BUILD_TYPE=Release && cmake --build build -j${JOBS} --target ORB_SLAM3 rgbd_summit
WORKDIR /opt/ORB_SLAM3
