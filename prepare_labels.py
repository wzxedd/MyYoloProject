"""
Prepare dataset labels for YOLO training:
- rename/move `dataset/labels/trai/*.xml.txt` -> `dataset/labels/train/*.txt`
- rename `dataset/labels/val/*.xml.txt` -> `dataset/labels/val/*.txt`
- copy classes.txt to `dataset/labels/classes.txt`
- create empty label files for images without labels

Usage:
  python prepare_labels.py
"""
import os
import shutil


ROOT = os.path.dirname(__file__)
DATA_ROOT = os.path.join(ROOT, 'dataset')
IMAGES_TRAIN = os.path.join(DATA_ROOT, 'images', 'train')
IMAGES_VAL = os.path.join(DATA_ROOT, 'images', 'val')
LABELS_DIR = os.path.join(DATA_ROOT, 'labels')


def ensure_dir(p):
    if not os.path.exists(p):
        os.makedirs(p)


def rename_label_files(src_dir, dst_dir):
    ensure_dir(dst_dir)
    moved = 0
    for fn in os.listdir(src_dir):
        src = os.path.join(src_dir, fn)
        if os.path.isdir(src):
            continue
        if fn.lower().endswith('.xml.txt') or fn.lower().endswith('.xml'):
            base = fn
            # strip .xml.txt or .xml
            if base.lower().endswith('.xml.txt'):
                newbase = base[:-8] + '.txt'
            elif base.lower().endswith('.xml'):
                newbase = base[:-4] + '.txt'
            else:
                newbase = base
            dst = os.path.join(dst_dir, newbase)
            shutil.copyfile(src, dst)
            moved += 1
        elif fn.lower().endswith('.txt') and fn != 'classes.txt':
            # already a txt label file
            dst = os.path.join(dst_dir, fn)
            shutil.copyfile(src, dst)
            moved += 1
    return moved


def copy_classes(src_dir, dst_dir):
    src = os.path.join(src_dir, 'classes.txt')
    if os.path.exists(src):
        ensure_dir(dst_dir)
        dst = os.path.join(dst_dir, 'classes.txt')
        shutil.copyfile(src, dst)
        return True
    return False


def create_empty_labels_for_images(images_dir, labels_dir):
    ensure_dir(labels_dir)
    created = 0
    for fn in os.listdir(images_dir):
        if not (fn.lower().endswith('.jpg') or fn.lower().endswith('.png') or fn.lower().endswith('.jpeg')):
            continue
        base = os.path.splitext(fn)[0]
        label_path = os.path.join(labels_dir, base + '.txt')
        if not os.path.exists(label_path):
            open(label_path, 'w', encoding='utf-8').close()
            created += 1
    return created


def main():
    print('Preparing labels...')
    # handle train
    src_train = os.path.join(LABELS_DIR, 'trai')
    dst_train = os.path.join(LABELS_DIR, 'train')
    if os.path.exists(src_train):
        moved = rename_label_files(src_train, dst_train)
    else:
        print('No', src_train, 'found; assuming labels already in train/')
        moved = 0
    # handle val
    src_val = os.path.join(LABELS_DIR, 'val')
    dst_val = src_val  # val is already val
    if os.path.exists(src_val):
        # rename files in-place if needed
        moved_val = rename_label_files(src_val, dst_val)
    else:
        moved_val = 0

    # copy classes
    copied = copy_classes(os.path.join(LABELS_DIR, 'trai'), LABELS_DIR) or copy_classes(LABELS_DIR, LABELS_DIR)

    # ensure every image has a label (create empty)
    created_train = create_empty_labels_for_images(IMAGES_TRAIN, dst_train)
    created_val = create_empty_labels_for_images(IMAGES_VAL, dst_val)

    print('Moved training labels:', moved)
    print('Moved/normalized val labels:', moved_val)
    print('Copied classes.txt to', os.path.join(LABELS_DIR, 'classes.txt') if copied else 'not found')
    print('Created empty train labels for images:', created_train)
    print('Created empty val labels for images:', created_val)
    print('Done.')


if __name__ == '__main__':
    main()
