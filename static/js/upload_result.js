
        // 初始化时检查是否需要展开按钮
document.querySelectorAll('.cat-comment').forEach(commentContainer => {
    const comment = commentContainer.querySelector('.comment');

            // 通过滚动高度判断是否需要展开
    const needsExpand = comment.scrollHeight > comment.clientHeight;

    if (needsExpand) {
        commentContainer.classList.add('needs-expand');
        const button = commentContainer.querySelector('.read-more');
        button.style.display = 'inline-block';

        button.addEventListener('click', function() {
            comment.classList.toggle('expanded');
            button.textContent = comment.classList.contains('expanded')
                        ? '收起'
                        : '展开全文';

                    // 展开后再次检查是否需要按钮
            if (comment.classList.contains('expanded')) {
                commentContainer.classList.remove('needs-expand');
            }
        });
    }
});



document.querySelectorAll('.read-more').forEach(function(button) {
    button.addEventListener('click', function() {
        const commentContainer = button.closest('.cat-comment');
        commentContainer.classList.toggle('expanded');
        button.textContent = commentContainer.classList.contains('expanded') ? '收起' : '展开全文';
    });
});


<!-- 添加图表库 -->
src="https://cdn.jsdelivr.net/npm/echarts@5.4.2/dist/echarts.min.js">

// 雷达图渲染
document.querySelectorAll('.radar-trigger').forEach(trigger => {
    const chartBox = trigger.nextElementSibling;

    trigger.addEventListener('mouseover', function() {
        const radarData = JSON.parse(chartBox.dataset.radar);
        renderRadar(chartBox, radarData);
        chartBox.style.display = 'block';
    });

    trigger.addEventListener('mouseout', () => {
        chartBox.style.display = 'none';
    });
});

function renderRadar(container, data) {
    // 数据校验和转换
    const validData = {
        "外貌": parseInt(data.外貌) || 5,
        "性格": parseInt(data.性格) || 5,
        "活跃度": parseInt(data.活跃度) || 5,
        "亲和力": parseInt(data.亲和力) || 5,
        "特别之处": parseInt(data.特别之处) || 5
    };

    const chart = echarts.init(container);
    const option = {
        radar: {
            indicator: Object.keys(validData).map(name => ({
                name,
                max: 10
            }))
        },
        series: [{
            type: 'radar',
            data: [{ value: Object.values(validData) }],
            areaStyle: { opacity: 0.3 }  // 添加视觉效果
        }]
    };
    chart.setOption(option);
}
