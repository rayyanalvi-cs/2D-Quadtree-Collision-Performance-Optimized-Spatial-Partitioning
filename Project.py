import pygame
import random
import os

pygame.init()

# Display settings
screen_width, screen_height = 1280, 720
screen = pygame.display.set_mode((screen_width, screen_height))
clock = pygame.time.Clock()
running = True

# ------------------- Image Loading Function -------------------
def load_image(path, size=None):
    try:
        if not os.path.exists(path):
            print(f"Image not found- debug -- {path}")
            surface = pygame.Surface(size) if size else pygame.Surface((50, 50))
            surface.fill((255, 0, 255))
            return surface
        image = pygame.image.load(path).convert_alpha()
        if size:
            image = pygame.transform.scale(image, size)
        return image
    except pygame.error as e:
        print(f"cannot load image - debug -- {path} - {e}")
        surface = pygame.Surface(size) if size else pygame.Surface((50, 50))
        surface.fill((255, 0, 255))
        return surface

# ------------------- Quadtree Functions -------------------
def create_quadtree(bounds, max_objects=3, max_levels=100, level=0):
    return {
        'bounds': bounds,
        'level': level,
        'max_objects': max_objects,
        'max_levels': max_levels,
        'objects': [],
        'nodes': []
    }

def get_quadtree_index(quadtree, obj):
    index = -1
    bounds = quadtree['bounds']
    vertical_midpoint = bounds.x + (bounds.width / 2)
    horizontal_midpoint = bounds.y + (bounds.height / 2)

    top_half = obj['rect'].y < horizontal_midpoint
    bottom_half = obj['rect'].y + obj['rect'].height > horizontal_midpoint
    left_half = obj['rect'].x < vertical_midpoint
    right_half = obj['rect'].x + obj['rect'].width > vertical_midpoint

    if top_half and left_half:
        index = 0
    elif top_half and right_half:
        index = 1
    elif bottom_half and left_half:
        index = 2
    elif bottom_half and right_half:
        index = 3

    return index

def split_quadtree(quadtree):
    bounds = quadtree['bounds']
    sub_width = bounds.width / 2
    sub_height = bounds.height / 2
    x = bounds.x
    y = bounds.y

    lv = quadtree['level']

    quadtree['nodes'] = [
        create_quadtree(pygame.Rect(x, y, sub_width, sub_height), level= lv +1),
        create_quadtree(pygame.Rect(x + sub_width, y, sub_width, sub_height), level=lv + 1),
        create_quadtree(pygame.Rect(x, y + sub_height, sub_width, sub_height), level=lv + 1),
        create_quadtree(pygame.Rect(x + sub_width, y + sub_height, sub_width, sub_height), level= lv +1)
    ]
    # This was redundant - HA
    # for node in quadtree['nodes']:
    #     node['level'] = quadtree['level'] + 1
        
# def insert_quadtree(quadtree, obj):
#     if quadtree['nodes']:
#         index = get_quadtree_index(quadtree, obj)
#         if index != -1:
#             insert_quadtree(quadtree['nodes'][index], obj)
#             return

#     quadtree['objects'].append(obj)
#     obj['current_node'] = quadtree

#       EDIT, this is stupid. it makes the quadtree not work like a quadtree - HA

#     # Only split if spaceship is inside AND object limit exceeded AND max level not reached
#     contains_player = any(o['type'] == 'spaceship' for o in quadtree['objects'])

#     # if contains_player and len(quadtree['objects']) > quadtree['max_objects'] and quadtree['level'] < quadtree['max_levels']:
#     #     if not quadtree['nodes']:
#     #         split_quadtree(quadtree)
#     i = 0
#     while i < len(quadtree['objects']):
#         index = get_quadtree_index(quadtree, quadtree['objects'][i])
#         if index != -1:
#             insert_quadtree(quadtree['nodes'][index], quadtree['objects'].pop(i))
#         else:
#             i += 1

def insert_quadtree(quadtree, obj):
    
    if quadtree['nodes']:
        index = get_quadtree_index(quadtree, obj)
        if index != -1:
            insert_quadtree(quadtree['nodes'][index], obj)
            return

    quadtree['objects'].append(obj)
    obj['current_node'] = quadtree

    if len(quadtree['objects']) > quadtree['max_objects'] and quadtree['level'] < quadtree['max_levels']:
        if not quadtree['nodes']:
            split_quadtree(quadtree)
        i = 0
        while i < len(quadtree['objects']):
            index = get_quadtree_index(quadtree, quadtree['objects'][i])
            if index != -1:
                insert_quadtree(quadtree['nodes'][index], quadtree['objects'].pop(i))
            else:
                i += 1

    
def remove_quadtree(quadtree, obj):
    if obj in quadtree['objects']:
        quadtree['objects'].remove(obj)
        collapse_quadtree(quadtree)
        return True
    if quadtree['nodes']:
        index = get_quadtree_index(quadtree, obj)
        if index != -1 and remove_quadtree(quadtree['nodes'][index], obj):
            collapse_quadtree(quadtree)
            return True
        for node in quadtree['nodes']:
            if remove_quadtree(node, obj):
                collapse_quadtree(quadtree)
                return True
    return False

def retrieve_quadtree(quadtree, obj):
    return_objects = []
    return_objects.extend(quadtree['objects'])
    if quadtree['nodes']:
        index = get_quadtree_index(quadtree, obj)
        if index != -1:
            return_objects.extend(retrieve_quadtree(quadtree['nodes'][index], obj))
        else:
            for node in quadtree['nodes']:
                return_objects.extend(retrieve_quadtree(node, obj))
    return return_objects


def update_quadtree_object(quadtree, obj):
    current_position = (obj['rect'].x, obj['rect'].y)
    if obj['last_position'] != current_position:
        needs_removal = False

        # Check if the object has a node and if it's still inside its current quadrant // Made it so that it only removes & reinserts if the object has escaped its tree bounds. - HA
        if not obj.get('current_node') or not obj['current_node']['bounds'].colliderect(obj['rect']):
            needs_removal = True

        if needs_removal:
            removed = False
            if obj.get('current_node'):
                removed = remove_quadtree(quadtree, obj)
                if not removed:
                    print(f"not removed {obj['last_position']}, insert anyway.")

            insert_quadtree(quadtree, obj)

        obj['last_position'] = current_position
#  Collapse logic if the objects not longer meet split threshold -- HA
def collapse_quadtree(quadtree):
    # global total_objects
    # if total_objects > 100:
    #     return None
    if not quadtree['nodes']:
        return
    
    total_objects = list(quadtree['objects'])
    for node in quadtree['nodes']:
        total_objects.extend(node['objects'])
        # tally child's objects
        if node['nodes']:
            for subnode in node['nodes']:
                total_objects.extend(subnode['objects'])
    
    if len(total_objects) <= quadtree['max_objects']:
        # Move everything back to root node
        quadtree['objects'] = total_objects
        quadtree['nodes'] = []



# ------------------- Draw Quadtree Bounds -------------------
def draw_quadtree(screen, quadtree):
    pygame.draw.rect(screen, (0, 255, 0), quadtree['bounds'], 1)
    for node in quadtree['nodes']:
        draw_quadtree(screen, node)

# ------------------- Initialize Game Objects -------------------
spaceship = {
    'rect': pygame.Rect(screen_width // 2, screen_height // 2, 50, 50),
    'image': load_image('player.png', (50, 50)),
    'speed': 5,
    'type': 'spaceship',
    'last_position': (screen_width // 2, screen_height // 2),
    'current_node': 'placeholder'
    
}

asteroids = []
total_objects = 1
for _ in range(31):
    total_objects += 1
    rect = pygame.Rect(random.randint(0, screen_width), random.randint(0, screen_height), 50, 50)
    vx, vy = random.uniform(-2, 2), random.uniform(-2, 2)
    while abs(vx) < 0.1 and abs(vy) < 0.1:
        vx, vy = random.uniform(-2, 2), random.uniform(-2, 2)
    asteroids.append({
        'rect': rect,
        'image': load_image('meteorBrown_med1.png', (50, 50)),
        'velocity': [vx, vy],
        'type': 'asteroid',
        'last_position': (rect.x, rect.y),
        'current_node': 'placeholder'
    })

background = load_image('6.png', (screen_width, screen_height))
game_quadtree = create_quadtree(pygame.Rect(0, 0, screen_width, screen_height))

insert_quadtree(game_quadtree, spaceship)
for asteroid in asteroids:
    insert_quadtree(game_quadtree, asteroid)
    asteroid['last_position'] = (asteroid['rect'].x, asteroid['rect'].y)

# ------------------- Main Game Loop -------------------
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    keys = pygame.key.get_pressed()
    if keys[pygame.K_a]:
        spaceship['rect'].x -= spaceship['speed']
    if keys[pygame.K_d]:
        spaceship['rect'].x += spaceship['speed']
    if keys[pygame.K_w]:
        spaceship['rect'].y -= spaceship['speed']
    if keys[pygame.K_s]:
        spaceship['rect'].y += spaceship['speed']

    spaceship['rect'].x = max(0, min(spaceship['rect'].x, screen_width - spaceship['rect'].width))
    spaceship['rect'].y = max(0, min(spaceship['rect'].y, screen_height - spaceship['rect'].height))

    for asteroid in asteroids:
        asteroid['rect'].x += asteroid['velocity'][0]
        asteroid['rect'].y += asteroid['velocity'][1]
        if asteroid['rect'].left <= 0 or asteroid['rect'].right >= screen_width:
            asteroid['velocity'][0] *= -1
        if asteroid['rect'].top <= 0 or asteroid['rect'].bottom >= screen_height:
            asteroid['velocity'][1] *= -1

    update_quadtree_object(game_quadtree, spaceship)
    for asteroid in asteroids:
        update_quadtree_object(game_quadtree, asteroid)

    nearby_objects = retrieve_quadtree(game_quadtree, spaceship)
    for obj in nearby_objects:
        if obj['type'] != 'spaceship' and spaceship['rect'].colliderect(obj['rect']):
            print(f"Collision between spaceship and {obj['type']}!")
    
    for asteroid in asteroids:
        nearby = retrieve_quadtree(game_quadtree, asteroid)
        for other in nearby:
            if other is not asteroid and other['type'] == 'asteroid':
                if asteroid['rect'].colliderect(other['rect']):
                    print('Asteroid collision')

    screen.fill((0, 0, 0))
    screen.blit(background, (0, 0))
    draw_quadtree(screen, game_quadtree)
    for asteroid in asteroids:
        screen.blit(asteroid['image'], asteroid['rect'])
    screen.blit(spaceship['image'], spaceship['rect'])

    pygame.display.flip()
    clock.tick(60)

pygame.quit()