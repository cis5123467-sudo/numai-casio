/* Production navigation/content checks independent of the target CPU. */
#define __attribute__(x)
#define PLATFORM_DEVICE 1
#define NUMAI_VERSION "test"
#define main calculator_main
#include "../src/main.c"
#undef main
void eadk_display_push_rect(eadk_rect_t rect, const eadk_color_t *pixels) { (void)rect; (void)pixels; }
#include <assert.h>
/* Conservative font width for a content-capacity check; actual rendering is
 * checked separately with screenshots from the G3A in the SuperH emulator. */
int casio_width(const char *s,int n,bool small,bool bold) {
    int length=(int)strlen(s); if(n>=0 && n<length)length=n;
    return length*(small?5:bold?8:7);
}
static int atom_counts[4];
static bool count_atoms;
void casio_text(int x,int y,const char *s,uint16_t a,uint16_t b,bool small,bool large,bool bold) {
    (void)a; (void)b; (void)small; (void)large; (void)bold;
    if (!count_atoms) return;
    const char *const elements[] = {"C", "H", "O", "Br"};
    for (int i = 0; i < 4; i++) if (!strcmp(s, elements[i])) {
        atom_counts[i]++;
        assert(x >= 0 && x + casio_width(s, -1, false, true) < EADK_SCREEN_WIDTH);
        assert(y >= 25 && y + 14 < FOOTER);
    }
}

void eadk_display_push_rect_uniform(eadk_rect_t r,eadk_color_t c) {(void)r;(void)c;}
extern const Course pinned_sciences[];

static bool grouped_count_is_lowered;

static void record_formula_index(int x, int y, const char *text, uint16_t ink, uint16_t paper, bool small) {
    (void)x; (void)ink; (void)paper;
    if (!strcmp(text, "4")) grouped_count_is_lowered = small && y > 96;
}

static void check_grouped_counts(void) {
    const MathCanvas canvas = {record_formula_index, rectangle, Ink, White};
    const char *const formulae[] = {"HOOC(CH_{2})_{4}COOH", "O=CH[CH(OH)]_{4}CH_{2}OH"};
    for (unsigned i = 0; i < sizeof(formulae) / sizeof(*formulae); i++) {
        grouped_count_is_lowered = false;
        paint_math(formulae[i], EADK_SCREEN_WIDTH - 22, 11, 100, &canvas);
        assert(grouped_count_is_lowered);
    }
}

static void check_summary_links(void) {
    int summaries = 0, links = 0, higher = 0, single = 0, multiple = 0;
    for (int course_index = 3; course_index < 6; course_index++) {
        course_selection = (Selection){course_index, 0};
        for (int chapter_index = 0; chapter_index < course()->count; chapter_index++) {
            chapter_selection = (Selection){chapter_index, 0};
            topic_selection = (Selection){0};
            page = Topics;
            choose();
            const Topic *summary = topic();
            assert(page == Reading && is_key_ideas(read_title));
            wrap_topic_reading();
            SearchMatch expected[SEARCH_LIMIT];
            int count = related_count, tagged = 0, heading = 0;
            memcpy(expected, related_matches, (size_t)count * sizeof(*expected));
            for (int line = 0; line < read_length; line++) {
                const WrappedLine *entry = &wrapped[line];
                if (entry->higher) tagged++;
                if (entry->source && !strncmp(entry->source, "Related equations (TOOLS)", 25)) heading++;
            }
            assert(heading == (count > 0));
            assert(read_length < WRAP_LIMIT);
            int marked = 0;
            handle_key(eadk_key_down, false, false);
            int offset = read_offset;
            for (int row = 0; row < count; row++) {
                const SearchMatch *match = &expected[row];
                const PhysicsEquation *target = match_equation(match);
                for (int previous = 0; previous < row; previous++)
                    assert(expected[previous].chemistry != match->chemistry || expected[previous].row != match->row);
                handle_key(eadk_key_var, false, false);
                if (count > 1) {
                    assert(page == RelatedEquations);
                    assert(!!higher_suffix(selection_text(page, row)) == target->higher);
                    related_selection.row = row;
                    handle_key(eadk_key_ok, false, false);
                }
                assert(page == PhysicsDetail && equation() == target);
                marked += target->higher;
                handle_key(eadk_key_back, false, false);
                assert(page == Reading && topic() == summary && read_content == summary->course);
                assert(reading_parent == Topics && read_offset == offset);
            }
            assert(tagged == marked);
            if (count > 1) {
                handle_key(eadk_key_var, false, false);
                handle_key(eadk_key_back, false, false);
                assert(page == Reading && read_content == summary->course && read_offset == offset);
                multiple++;
            } else if (count == 1) single++;
            higher += marked;
            links += count;
            summaries++;
        }
    }
    assert(summaries == 34 && links == 109 && higher == 29 && single && multiple);
    puts("All 109 links across 34 Key Ideas pages opened the intended fact sheet and restored the summary and its scroll position (29 Higher-only).");
}

int main(void) {
    int retained=0, summaries=0;
    for (int s=0;s<3;s++) {
        const Course *old=&pinned_sciences[s], *now=&courses[s+3];
        assert(old->count==now->count);
        for(int ch=0;ch<old->count;ch++) {
            const Chapter *a=&old->chapters[ch], *b=&now->chapters[ch];
            assert(a->count==b->count);
            assert(!strcmp(b->topics[0].title,"Key Ideas"));
            summaries++;
            for(int i=0;i<a->count;i++) {
                const Topic *before=&a->topics[i], *after=NULL;
                for(int j=0;j<b->count;j++) if(!strcmp(before->title,b->topics[j].title))after=&b->topics[j];
                assert(after);
                if (s != 2 || strncmp(before->course, "4.7.", 4))
                    assert(!strcmp(after->course,before->course)); /* Organic notes are pinned by the r2 manifest. */
                if(before->example)assert(after->example && !strcmp(after->example,before->example));
                if(s==2)retained++;
            }
        }
    }
    assert(retained==162 && summaries==34);
    int index=-1;
    for(int i=0;i<course_count;i++) if(!strcmp(courses[i].code,"8462"))index=i;
    assert(index>=0); course_selection=(Selection){index,0};
    const Course *chem=course(); assert(chem->count==13);
    int pages=0,maxlines=0;
    for(int c=0;c<chem->count;c++) {
        chapter_selection=(Selection){c,0};const Chapter *ch=chapter();
        for(int t=0;t<ch->count;t++) {
            topic_selection=(Selection){t,0};const Topic *item=topic();
            assert(item->course && *item->course);
            page=Topics;choose();assert(page==Reading && read_content==item->course);
            read_length=0;wrap_topic_reading();assert(read_length<WRAP_LIMIT-3);
            if(read_length>maxlines)maxlines=read_length;
            find_related();if(related_count) {
                handle_key(eadk_key_var,false,false);
                for(int i=0;i<3 && page!=Reading;i++)handle_key(eadk_key_back,false,false);
                assert(page==Reading && read_content==item->course);
            }
            pages++;
        }
    }
    assert(pages==162);
    chapter_selection=(Selection){3,0}; assert(chapter()->count==18);
    assert(strstr(chapter()->topics[1].course,"CuO + C"));
    assert(strstr(chapter()->topics[2].course,"Aluminium"));
    assert(strstr(chapter()->topics[11].course,"0.0800"));
    page=Search;equation_search=false;
    set_field(&search_query,"chemistry cryolite",false);refresh_search();assert(search_total>0);
    page=CasMenu;
    assert(handle_key(eadk_key_four,false,false));
    assert(page==OrganicFamilies);
    int diagrams=0, equations=0, stages=0;
    for(int f=0;f<organic_family_count;f++) {
        organic_family=(Selection){f,0};
        choose();
        assert(page==OrganicList);
        for(int i=0;i<organic_families[f].count;i++) {
            organic_choice=(Selection){i,0};
            choose();
            assert(page==OrganicDetail);
            int entry = selected_organic_entry();
            OrganicTopic target = organic_entry_topic(entry);
            int stage = 0;
            if (entry < OrganicReactionFirst) {
                const OrganicMolecule *molecule = &organic_molecules[entry];
                memset(atom_counts, 0, sizeof(atom_counts));
                count_atoms = true;
                draw_organic_structure(molecule, EADK_SCREEN_WIDTH / 2, 98, false, White, 0);
                count_atoms = false;
                const char *formula = molecule->formula;
                int expected[4] = {0};
                while (*formula) {
                    int element = *formula == 'C' ? 0 : *formula == 'H' ? 1 : *formula == 'O' ? 2 : 3;
                    formula += element == 3 ? 2 : 1;
                    int count = 1;
                    if (*formula == '_') {
                        assert(formula[1] == '{');
                        count = atoi(formula + 2);
                        formula = strchr(formula, '}') + 1;
                    }
                    expected[element] += count;
                }
                assert(!memcmp(expected, atom_counts, sizeof(expected)));
                diagrams++;
            } else {
                const OrganicReaction *reaction = &organic_reactions[entry - OrganicReactionFirst];
                handle_key(eadk_key_left, false, false);
                assert(organic_reference_stage == 0);
                while (stage < reaction->stage_count) {
                    stage++;
                    handle_key(eadk_key_right, false, false);
                    assert(organic_reference_stage == stage);
                }
                handle_key(eadk_key_right, false, false);
                assert(organic_reference_stage == stage);
                stages += stage;
                equations++;
            }
            assert(handle_key(eadk_key_toolbox,false,false));
            assert(page == Reading && !strcmp(course()->code, "8462"));
            assert(!strcmp(read_title, organic_topic_titles[target]));
            assert(!strncmp(read_content, organic_topic_sections[target], strlen(organic_topic_sections[target])));
            read_length = 0;
            wrap_topic_reading();
            bool has_diagram = false;
            for (int line = 0; line < read_length; line++) if (!wrapped[line].source) has_diagram = true;
            assert(has_diagram);
            handle_key(eadk_key_down, false, false);
            int offset = read_offset;
            const char *notes = read_content;
            handle_key(eadk_key_ok, false, false);
            assert(page == OrganicTopicList && count_for(page) > 0);
            handle_key(eadk_key_ok, false, false);
            assert(page == OrganicTopicDetail && organic_topic_stage == 0);
            handle_key(eadk_key_toolbox, false, false);
            assert(page == Reading && read_offset == offset && read_content == notes);
            int row = topic_selection.row;
            handle_key(eadk_key_toolbox, false, false);
            assert(page == Topics && topic_selection.row == row);
            back();
            assert(page == OrganicDetail && selected_organic_entry() == entry && organic_reference_stage == stage);
            back();
        }
        page=OrganicFamilies;
    }
    assert(diagrams == 39 && equations == 18 && stages == 68);
    page=PhysicsList;
    chemistry_sheet=false;
    physics_list_selection=(Selection){0};
    assert(handle_key(eadk_key_zero,false,false));
    assert(physics_list_selection.row==35);
    assert(handle_key(eadk_key_zero,false,false));
    assert(physics_list_selection.row==0);
    assert(handle_key(eadk_key_xnt,false,true)); /* Casio ALPHA+A: tenth row. */
    assert(page==PhysicsDetail && physics_selection.row==8);
    check_grouped_counts();
    check_summary_links();
    printf("34 first-position Key Ideas pages, all 162 Chemistry entries, 39 structures, 18 equations and 68 reaction steps, menu shortcuts and search passed. Maximum %d Chemistry lines.\n",maxlines);
}
