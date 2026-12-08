// This file is distributed under the MIT license.
// See the LICENSE file for details.


#ifndef RAYTRACER_HPP
#define RAYTRACER_HPP

#include <vector>
#include <string>
#include "utils.hpp"
#include "scene.hpp"

struct Statistics {
    // we had overflow so changed to long long
    long long flakeChecks = 0;
    int hits = 0;
    int snowflakeGenerations = 0;
};

class RayTracer {
public:
    RayTracer(int width, int height);
    void set_scene(Scene* scene);
    void setup(); // one-time: generate the snowflake field
    void render_tile(int x0, int y0, int w, int h, std::vector<Color>& out_pixels);
    void save_image(const std::string& filename, const std::vector<Color>& pixels);

    Statistics get_statistics() const {
        return stats;
    }

    // For assignment 4 task 2 - we need to collect statistics for both AABB on and off
    void set_use_aabb(bool enabled) { use_aabb = enabled; }

    // For assignment 4  task 3- making the distance settable to a parameter.
    void set_max_ray_distance(double d) { max_ray_distance = d; }

private:
    int width, height;
    Scene* scene;
    Statistics stats;
    bool use_aabb = true;
    double max_ray_distance = 8.0;

    // Populated once by setup(), reused by every render_tile() call.
    std::vector<Vec3> snowflakes;

    std::vector<Vec3> snowflakes_in_bbox;

    bool intersect_sphere(const Vec3& ray_orig, const Vec3& ray_dir,
                          const Sphere& sphere, double& t);
    bool intersect_plane(const Vec3& ray_orig, const Vec3& ray_dir,
                         const Plane& plane, double& t);
};

#endif
