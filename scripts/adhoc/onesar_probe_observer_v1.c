/* ProtStruct output-only Probe observer, 2026-12-06.
 * This repository-authored include is separate from the unchanged Apache-2.0
 * upstream Probe source. It changes no vendor atom, selection, calculation or
 * output field. It is not evidence about the internals of an installed binary.
 * Included immediately after probe.h in the separately built observer only.
 */
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

typedef struct {
   const atom *address;
   size_t parent_id;
} t05_observer_node;

static FILE *t05_observer_file = NULL;
static t05_observer_node *t05_observer_nodes = NULL;
static size_t t05_observer_size = 0;
static size_t t05_observer_originals = 0;
static size_t t05_observer_rows = 0;
static size_t t05_observer_count_events = 0;
static int t05_observer_phase_number = 0;

static void t05_observer_fail(const char *message)
{
   fprintf(stderr, "ProtStruct observer failure: %s\n", message);
   exit(EXIT_FAILURE);
}

static size_t t05_observer_find(const atom *a)
{
   size_t index;
   for (index = 0; index < t05_observer_size; index++) {
      if (t05_observer_nodes[index].address == a) { return index + 1; }
   }
   return 0;
}

static size_t t05_observer_register(const atom *a, size_t parent_id)
{
   t05_observer_node *replacement;
   if (!a || t05_observer_find(a)) { t05_observer_fail("duplicate or null node"); }
   if (t05_observer_size >= SIZE_MAX / sizeof(*replacement) - 1) {
      t05_observer_fail("node registry capacity overflow");
   }
   replacement = (t05_observer_node *)realloc(t05_observer_nodes,
                   (t05_observer_size + 1) * sizeof(*replacement));
   if (!replacement) { t05_observer_fail("node registry allocation failed"); }
   t05_observer_nodes = replacement;
   t05_observer_nodes[t05_observer_size].address = a;
   t05_observer_nodes[t05_observer_size].parent_id = parent_id;
   t05_observer_size++;
   return t05_observer_size;
}

static void t05_observer_hex(const char *text, size_t width, int bounded_string)
{
   size_t index;
   for (index = 0; index < width; index++) {
      unsigned char value = (unsigned char)text[index];
      if (bounded_string && value == 0) { break; }
      fprintf(t05_observer_file, "%02x", (unsigned int)value);
   }
}

static void t05_observer_node_row(const atom *a)
{
   size_t id = t05_observer_find(a);
   size_t parent;
   if (!id || !a->r) { t05_observer_fail("unregistered node or missing residue"); }
   parent = t05_observer_nodes[id - 1].parent_id;
   fprintf(t05_observer_file, "N\t%zu\t%zu\t%d\t%d\t%d\t%d\t%d\t%d\t",
           id, parent, a->flags, a->props, a->elem, a->r->model,
           a->r->file, a->r->resid);
   t05_observer_hex(a->r->chain, 4, 1); fputc('\t', t05_observer_file);
   t05_observer_hex(a->r->segid, 4, 1); fputc('\t', t05_observer_file);
   t05_observer_hex(a->r->Hy36resno, 4, 1); fputc('\t', t05_observer_file);
   t05_observer_hex(a->r->resname, 3, 1); fputc('\t', t05_observer_file);
   t05_observer_hex(a->atomname, 4, 1); fputc('\t', t05_observer_file);
   t05_observer_hex(&a->r->resInsCode, 1, 0); fputc('\t', t05_observer_file);
   t05_observer_hex(&a->altConf, 1, 0);
   fprintf(t05_observer_file, "\t%a\t%a\t%a\t%a\t%a\t%d\n",
           a->loc.x, a->loc.y, a->loc.z, (double)a->occ, (double)a->bval,
           parent != 0);
   t05_observer_rows++;
}

static size_t t05_observer_phase(const char *name, const atom *head)
{
   const atom *a;
   size_t visited = 0;
   const char *expected[] = {"original", "effective", "count"};
   if (!t05_observer_file || t05_observer_phase_number >= 3 ||
       strcmp(name, expected[t05_observer_phase_number]) != 0) {
      t05_observer_fail("unsupported or repeated phase");
   }
   fprintf(t05_observer_file, "B\t%s\n", name);
   for (a = head; a; a = a->next) {
      t05_observer_node_row(a);
      visited++;
      if (visited > t05_observer_size) { t05_observer_fail("cyclic atom list"); }
   }
   fprintf(t05_observer_file, "E\t%s\t%zu\n", name, visited);
   if (visited != t05_observer_size) { t05_observer_fail("incomplete atom traversal"); }
   if (fflush(t05_observer_file) || ferror(t05_observer_file)) {
      t05_observer_fail("sidecar phase write failed");
   }
   t05_observer_phase_number++;
   return visited;
}

static void t05_observer_begin(const atom *head)
{
   const char *path = getenv("PROTSTRUCT_PROBE_OBSERVER_TRACE");
   const atom *a;
   int descriptor;
   if (t05_observer_file || !path || path[0] != '/') {
      t05_observer_fail("one absolute fresh sidecar path is required");
   }
   descriptor = open(path, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0600);
   if (descriptor < 0) { t05_observer_fail("exclusive sidecar open failed"); }
   t05_observer_file = fdopen(descriptor, "w");
   if (!t05_observer_file) {
      close(descriptor);
      t05_observer_fail("sidecar stream open failed");
   }
   fputs("PROTSTRUCT_PROBE_OBSERVER\t1\n", t05_observer_file);
   for (a = head; a; a = a->next) { t05_observer_register(a, 0); }
   t05_observer_originals = t05_observer_size;
   t05_observer_phase("original", head);
}

static void t05_observer_generated(const atom *created, const atom *parent, int moving)
{
   size_t parent_id = t05_observer_find(parent);
   size_t id;
   if (!t05_observer_file || t05_observer_phase_number != 1 || moving ||
       !parent_id || parent_id > t05_observer_originals || created->elem != atomHOd) {
      t05_observer_fail("unsupported generated-node lineage");
   }
   id = t05_observer_register(created, parent_id);
   fprintf(t05_observer_file, "G\t%zu\t%zu\n", id, parent_id);
   if (fflush(t05_observer_file) || ferror(t05_observer_file)) {
      t05_observer_fail("generated-node sidecar write failed");
   }
}

static void t05_observer_count(const atom *head, int flag, int count)
{
   size_t visited;
   if (t05_observer_phase_number != 2 || t05_observer_count_events) {
      t05_observer_fail("unsupported count invocation");
   }
   visited = t05_observer_phase("count", head);
   fprintf(t05_observer_file, "C\t%d\t%d\t%zu\n", flag, count, visited);
   t05_observer_count_events++;
   if (fflush(t05_observer_file) || ferror(t05_observer_file)) {
      t05_observer_fail("count sidecar write failed");
   }
}

static void t05_observer_finish(void)
{
   int descriptor;
   if (!t05_observer_file || t05_observer_phase_number < 2 ||
       (t05_observer_phase_number == 3 && t05_observer_count_events != 1)) {
      t05_observer_fail("missing supported observer phases");
   }
   fprintf(t05_observer_file, "Z\t%zu\t%zu\t%zu\t%zu\n", t05_observer_originals,
           t05_observer_size - t05_observer_originals, t05_observer_rows,
           t05_observer_count_events);
   descriptor = fileno(t05_observer_file);
   if (fflush(t05_observer_file) || ferror(t05_observer_file) || fsync(descriptor)) {
      t05_observer_fail("final sidecar write failed");
   }
   if (fclose(t05_observer_file)) { t05_observer_fail("final sidecar close failed"); }
   t05_observer_file = NULL;
   free(t05_observer_nodes);
   t05_observer_nodes = NULL;
}
