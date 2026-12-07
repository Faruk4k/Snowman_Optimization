#!/bin/bash
#SBATCH --nodes=1
#SBATCH --partition=intelsr_short
#SBATCH --ntasks=96
#SBATCH --cpus-per-task=1
#SBATCH --time=02:00:00
#SBATCH --job-name=snowman_task3_sweep
#SBATCH --output=task3_sweep_%j.out
#SBATCH --error=task3_sweep_%j.err
#SBATCH --exclusive

unset SLURM_EXPORT_ENV

## Load modules
module purge
module load OpenMPI/4.1.6-GCC-13.2.0

## Build commands
make clean -C ../.. CXX=mpicxx
make -C ../.. CXX=mpicxx

mkdir -p task3_sweep

IMAGE_SIZE=1024
NUM_SNOWMEN=4
TILE_SIZES=(8 16 32 64)
DISTANCES=(2 4 8 16)
NAIVE_TILE_SIZE=32   # tile size doesnt affect naive so I set constant

# AABB on-  all max_ray_distance x tile_size combinations for task 3 
for dist in "${DISTANCES[@]}"; do
    for tile in "${TILE_SIZES[@]}"; do
        echo "Running AABB: tile_size=$tile max_ray_distance=$dist"
        out="task3_sweep/aabb_dist${dist}_tile${tile}"
        mpirun -np 96 ../../snowman $IMAGE_SIZE $NUM_SNOWMEN $tile 1 $dist > "${out}.out"
        mv output.ppm "${out}.ppm"
    done
done

# Naive sweep- across max_ray_distance only  for task 2 
for dist in "${DISTANCES[@]}"; do
    echo "Running naive: max_ray_distance=$dist"
    out="task3_sweep/naive_dist${dist}"
    mpirun -np 96 ../../snowman $IMAGE_SIZE $NUM_SNOWMEN $NAIVE_TILE_SIZE 0 $dist > "${out}.out"
    mv output.ppm "${out}.ppm"
done

echo "Task 2 / Task 3 sweep runs completed"
