from django.shortcuts import render, get_object_or_404, redirect
from django.utils import timezone
from django.core.paginator import Paginator
from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

from .models import Post, Category, Comment
from .forms import PostForm, CommentForm

User = get_user_model()


# Вспомогательная функция для получения опубликованных постов
def get_posts():
    return Post.objects.select_related(
        'category', 'location', 'author'
    ).filter(
        is_published=True,
        category__is_published=True,
        pub_date__lte=timezone.now()
    ).order_by('-pub_date')


def paginate(request, queryset):
    paginator = Paginator(queryset, 10)  # 10 постов на страницу
    page_number = request.GET.get('page')
    return paginator.get_page(page_number)


# --- Основные страницы ---

def index(request):
    template = 'blog/index.html'
    posts = get_posts()
    page_obj = paginate(request, posts)
    context = {'post_list': page_obj, 'page_obj': page_obj}
    return render(request, template, context)


from django.http import Http404

def post_detail(request, post_id):
    template = 'blog/detail.html'
    post = get_object_or_404(Post, id=post_id)
    
    if request.user != post.author:
        if (not post.is_published or 
            post.pub_date > timezone.now() or 
            (post.category and not post.category.is_published)):
            raise Http404("Публикация не найдена")
            
    comments = post.comments.all()
    form = CommentForm()
    context = {
        'post': post, 
        'comments': comments, 
        'comment_form': form,  # Передаём как comment_form
    }
    return render(request, template, context)


def category_posts(request, category_slug):
    template = 'blog/category.html'
    category = get_object_or_404(Category, slug=category_slug, is_published=True)
    posts = get_posts().filter(category=category)
    page_obj = paginate(request, posts)
    context = {'category': category, 'post_list': page_obj, 'page_obj': page_obj}
    return render(request, template, context)


def profile(request, username):
    template = 'blog/profile.html'
    user = get_object_or_404(User, username=username)
    posts = Post.objects.filter(author=user).order_by('-pub_date')
    
    # Скрываем отложенные и снятые посты от других пользователей
    if request.user != user:
        posts = posts.filter(
            is_published=True,
            category__is_published=True,
            pub_date__lte=timezone.now()
        )
    
    page_obj = paginate(request, posts)
    context = {'profile_user': user, 'post_list': page_obj, 'page_obj': page_obj}
    return render(request, template, context)


# --- Действия с постами ---

@login_required
def post_create(request):
    form = PostForm(request.POST or None, files=request.FILES or None)
    if form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/create.html', {'form': form})


@login_required
def post_edit(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    if request.user != post.author:
        return redirect('blog:post_detail', post_id=post.id)
    
    form = PostForm(request.POST or None, files=request.FILES or None, instance=post)
    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post.id)
    return render(request, 'blog/create.html', {'form': form})


@login_required
def post_delete(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    if request.user != post.author:
        return redirect('blog:post_detail', post_id=post.id)
    
    if request.method == 'POST':
        post.delete()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/detail.html', {'post': post, 'is_delete': True})


# --- Комментарии ---

@login_required
def add_comment(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    form = CommentForm(request.POST or None)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.post = post
        comment.author = request.user
        comment.save()
    return redirect('blog:post_detail', post_id=post.id)


@login_required
def edit_comment(request, post_id, comment_id):
    post = get_object_or_404(Post, id=post_id)
    comment = get_object_or_404(Comment, id=comment_id, post=post)
    
    print(f"Edit comment: id={comment.id}, text='{comment.text}'")
    
    if request.user != comment.author:
        return redirect('blog:post_detail', post_id=post.id)

    if request.method == 'POST':
        form = CommentForm(request.POST, instance=comment)
        if form.is_valid():
            form.save()
            return redirect('blog:post_detail', post_id=post.id)
    else:
        form = CommentForm(instance=comment)

    return render(request, 'blog/detail.html', {
        'post': post,
        'comments': post.comments.all(),
        'comment_form': CommentForm(),
        'edit_form': form,
        'edited_comment': comment,
    })

@login_required
def delete_comment(request, post_id, comment_id):
    comment = get_object_or_404(Comment, id=comment_id, post_id=post_id)
    if request.user != comment.author:
        return redirect('blog:post_detail', post_id=post_id)
    
    if request.method == 'POST':
        comment.delete()
        return redirect('blog:post_detail', post_id=post_id)
    
    # При GET-запросе рендерим detail.html
    post = comment.post
    comments = post.comments.all()
    return render(request, 'blog/detail.html', {
        'post': post,
        'comments': comments,
        'comment_form': CommentForm(),  # Пустая форма для добавления
        'edit_form': CommentForm(),  # Пустая форма для редактирования
    })

from django.contrib.auth.forms import UserCreationForm

def registration(request):
    form = UserCreationForm(request.POST or None)
    if form.is_valid():
        user = form.save()
        # Автоматически логиним после регистрации
        from django.contrib.auth import login
        login(request, user)
        return redirect('blog:profile', username=user.username)
    return render(request, 'registration/registration.html', {'form': form})

from django.contrib.auth.forms import UserChangeForm

@login_required
def profile_edit(request):
    if request.method == 'POST':
        form = UserChangeForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            return redirect('blog:profile', username=request.user.username)
    else:
        form = UserChangeForm(instance=request.user)
    return render(request, 'blog/user.html', {'form': form})

from django.shortcuts import render

def page_not_found(request, exception):
    return render(request, 'pages/404.html', status=404)

def server_error(request):
    return render(request, 'pages/500.html', status=500)

def csrf_failure(request, reason=""):
    return render(request, 'pages/403csrf.html', status=403)